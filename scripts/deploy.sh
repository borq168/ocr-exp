#!/bin/bash

set -e

# 配置参数
DOCKER_REGISTRY=${DOCKER_REGISTRY:-"your-dockerhub-username"}
IMAGE_TAG=${IMAGE_TAG:-"latest"}
COMPOSE_FILE=${COMPOSE_FILE:-"docker-compose.yml"}

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

echo_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

echo_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查必需的工具
check_requirements() {
    echo_info "检查系统环境..."
    
    if ! command -v docker &> /dev/null; then
        echo_error "Docker 未安装，请先安装Docker"
        echo_info "安装命令: curl -fsSL https://get.docker.com | sh"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        echo_error "Docker Compose 未安装，请先安装Docker Compose"
        echo_info "安装命令: apt-get install docker-compose-plugin"
        exit 1
    fi
    
    # 检查Docker服务状态
    if ! docker info &> /dev/null; then
        echo_error "Docker服务未运行，请启动Docker服务"
        echo_info "启动命令: systemctl start docker"
        exit 1
    fi
    
    echo_success "系统环境检查完成"
}

# 检查配置文件
check_config() {
    echo_info "检查配置文件..."
    
    if [[ ! -f "${COMPOSE_FILE}" ]]; then
        echo_error "找不到 ${COMPOSE_FILE} 文件"
        exit 1
    fi
    
    if [[ ! -f ".env" ]] && [[ ! -f ".env.template" ]]; then
        echo_warning "找不到环境变量文件，将使用默认配置"
    fi
    
    echo_success "配置文件检查完成"
}

# 显示部署信息
show_deploy_info() {
    echo_info "部署配置信息:"
    echo "  - Docker Registry: ${DOCKER_REGISTRY}"
    echo "  - Image Tag: ${IMAGE_TAG}"
    echo "  - Compose File: ${COMPOSE_FILE}"
    echo "  - 后端镜像: ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG}"
    echo "  - 前端镜像: ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG}"
    echo ""
}

# 确认部署
confirm_deploy() {
    show_deploy_info
    
    read -p "是否继续部署? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo_info "已取消部署"
        exit 0
    fi
}

# 检查环境变量
check_env_vars() {
    echo_info "检查环境变量..."
    
    # 检查必需的环境变量
    local required_vars=("LLM_API_KEY")
    local missing_vars=()
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        echo_error "缺少必需的环境变量:"
        printf '  - %s\n' "${missing_vars[@]}"
        echo_info "请设置环境变量或创建.env文件"
        echo_warning "示例: export LLM_API_KEY=your-api-key"
        exit 1
    fi
    
    echo_success "环境变量检查完成"
}

# 创建必需的目录
create_directories() {
    echo_info "创建必需的目录..."
    
    local dirs=("data/db" "data/minio" "data/redis" "logs")
    
    for dir in "${dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir"
            echo_info "创建目录: $dir"
        fi
    done
    
    # 设置权限
    chmod 755 data/db data/minio data/redis logs
    
    echo_success "目录创建完成"
}

# 停止现有服务
stop_services() {
    echo_info "停止现有服务..."
    
    if docker-compose -f "${COMPOSE_FILE}" ps | grep -q "Up"; then
        docker-compose -f "${COMPOSE_FILE}" down
        echo_success "现有服务已停止"
    else
        echo_info "没有运行中的服务"
    fi
}

# 拉取最新镜像
pull_images() {
    echo_info "拉取最新镜像..."
    
    export DOCKER_REGISTRY
    export IMAGE_TAG
    
    # 拉取应用镜像
    docker pull ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG}
    docker pull ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG}
    
    # 拉取基础镜像
    docker-compose -f "${COMPOSE_FILE}" pull minio redis nginx
    
    echo_success "镜像拉取完成"
}

# 启动服务
start_services() {
    echo_info "启动服务..."
    
    export DOCKER_REGISTRY
    export IMAGE_TAG
    
    # 启动基础服务
    docker-compose -f "${COMPOSE_FILE}" up -d minio redis
    
    # 等待基础服务启动
    echo_info "等待基础服务启动..."
    sleep 10
    
    # 启动应用服务
    docker-compose -f "${COMPOSE_FILE}" up -d backend frontend
    
    # 根据配置启动Nginx
    if docker-compose -f "${COMPOSE_FILE}" config | grep -q "nginx:"; then
        docker-compose -f "${COMPOSE_FILE}" up -d nginx
    fi
    
    echo_success "服务启动完成"
}

# 健康检查
health_check() {
    echo_info "执行健康检查..."
    
    local max_attempts=30
    local attempt=1
    
    while [[ $attempt -le $max_attempts ]]; do
        echo_info "健康检查尝试 $attempt/$max_attempts"
        
        # 检查后端服务
        if curl -f http://localhost:8000/health &> /dev/null; then
            echo_success "后端服务健康"
            
            # 检查前端服务
            if curl -f http://localhost:8080/health &> /dev/null; then
                echo_success "前端服务健康"
                return 0
            fi
        fi
        
        echo_info "等待服务启动..."
        sleep 10
        ((attempt++))
    done
    
    echo_error "健康检查失败，请检查服务状态"
    docker-compose -f "${COMPOSE_FILE}" logs --tail=50
    return 1
}

# 显示服务状态
show_services_status() {
    echo_info "服务状态:"
    docker-compose -f "${COMPOSE_FILE}" ps
    
    echo ""
    echo_info "访问地址:"
    echo "  - 前端界面: http://localhost:8080"
    echo "  - 后端API: http://localhost:8000"
    echo "  - API文档: http://localhost:8000/docs"
    echo "  - MinIO控制台: http://localhost:9001 (admin/admin123456)"
    
    if docker-compose -f "${COMPOSE_FILE}" config | grep -q "nginx:"; then
        echo "  - Nginx代理: http://localhost"
    fi
}

# 显示日志
show_logs() {
    echo_info "最近的日志:"
    docker-compose -f "${COMPOSE_FILE}" logs --tail=20
}

# 清理函数
cleanup_on_error() {
    echo_error "部署过程中出现错误"
    echo_info "显示错误日志:"
    docker-compose -f "${COMPOSE_FILE}" logs --tail=50
    
    read -p "是否回滚到之前的状态? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose -f "${COMPOSE_FILE}" down
        echo_info "服务已停止"
    fi
}

# 备份数据
backup_data() {
    if [[ -d "data" ]]; then
        echo_info "备份现有数据..."
        local backup_dir="backup_$(date +%Y%m%d_%H%M%S)"
        cp -r data "$backup_dir"
        echo_success "数据已备份到: $backup_dir"
    fi
}

# 主函数
main() {
    echo_info "开始VPS部署..."
    echo_info "目标架构: x86_64"
    
    # 设置错误处理
    trap cleanup_on_error ERR
    
    check_requirements
    check_config
    confirm_deploy
    check_env_vars
    
    backup_data
    create_directories
    stop_services
    pull_images
    start_services
    
    if health_check; then
        echo_success "部署成功!"
        show_services_status
    else
        echo_error "部署失败，请检查日志"
        show_logs
        exit 1
    fi
}

# 显示帮助信息
show_help() {
    echo "用法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  -r, --registry    Docker仓库地址 (默认: your-dockerhub-username)"
    echo "  -t, --tag         镜像标签 (默认: latest)"
    echo "  -f, --file        Docker Compose文件 (默认: docker-compose.yml)"
    echo "  --logs            部署完成后显示日志"
    echo "  --no-confirm      跳过确认提示"
    echo "  -h, --help        显示帮助信息"
    echo ""
    echo "环境变量:"
    echo "  DOCKER_REGISTRY   Docker仓库地址"
    echo "  IMAGE_TAG         镜像标签"
    echo "  LLM_API_KEY       大模型API密钥 (必需)"
    echo ""
    echo "示例:"
    echo "  $0 -r myusername -t v1.0.0"
    echo "  LLM_API_KEY=sk-xxx $0 --no-confirm"
}

# 解析命令行参数
SHOW_LOGS_AFTER=false
NO_CONFIRM=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -r|--registry)
            DOCKER_REGISTRY="$2"
            shift 2
            ;;
        -t|--tag)
            IMAGE_TAG="$2"
            shift 2
            ;;
        -f|--file)
            COMPOSE_FILE="$2"
            shift 2
            ;;
        --logs)
            SHOW_LOGS_AFTER=true
            shift
            ;;
        --no-confirm)
            NO_CONFIRM=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo_error "未知参数: $1"
            show_help
            exit 1
            ;;
    esac
done

# 检查必需参数
if [[ "${DOCKER_REGISTRY}" == "your-dockerhub-username" ]]; then
    echo_error "请设置你的DockerHub用户名:"
    echo "  方式1: $0 -r your-username"
    echo "  方式2: export DOCKER_REGISTRY=your-username && $0"
    exit 1
fi

# 跳过确认
if [[ "$NO_CONFIRM" == "true" ]]; then
    confirm_deploy() {
        show_deploy_info
    }
fi

# 运行主函数
main

# 显示日志
if [[ "$SHOW_LOGS_AFTER" == "true" ]]; then
    echo ""
    echo_info "=== 服务日志 ==="
    docker-compose -f "${COMPOSE_FILE}" logs --tail=50
fi