#!/bin/bash

set -e

# 配置参数
DOCKER_REGISTRY=${DOCKER_REGISTRY:-"your-dockerhub-username"}
IMAGE_TAG=${IMAGE_TAG:-"latest"}
PLATFORM="linux/amd64"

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
    echo_info "检查必需的工具..."
    
    if ! command -v docker &> /dev/null; then
        echo_error "Docker 未安装"
        exit 1
    fi
    
    if ! docker buildx version &> /dev/null; then
        echo_error "Docker Buildx 未安装"
        exit 1
    fi
    
    echo_success "工具检查完成"
}

# 检查DockerHub登录状态
check_docker_login() {
    echo_info "检查Docker登录状态..."
    
    if ! docker info | grep -q "Username"; then
        echo_warning "未登录DockerHub，请先执行: docker login"
        echo_info "正在尝试登录..."
        docker login
    else
        echo_success "已登录DockerHub"
    fi
}

# 确认配置
confirm_config() {
    echo_info "当前配置:"
    echo "  - Docker Registry: ${DOCKER_REGISTRY}"
    echo "  - Image Tag: ${IMAGE_TAG}"
    echo "  - Target Platform: ${PLATFORM}"
    echo "  - Backend Image: ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG}"
    echo "  - Frontend Image: ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG}"
    echo ""
    
    read -p "是否继续构建和推送? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo_info "已取消构建"
        exit 0
    fi
}

# 创建buildx构建器
setup_buildx() {
    echo_info "设置Docker buildx构建器..."
    
    # 创建或使用现有的构建器
    if ! docker buildx ls | grep -q "multiarch"; then
        docker buildx create --name multiarch --use --platform linux/amd64,linux/arm64
    else
        docker buildx use multiarch
    fi
    
    # 启动构建器
    docker buildx inspect --bootstrap
    
    echo_success "构建器设置完成"
}

# 构建后端镜像
build_backend() {
    echo_info "构建后端镜像..."
    
    docker buildx build \
        --platform ${PLATFORM} \
        --tag ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG} \
        --tag ${DOCKER_REGISTRY}/invoice-audit-api:latest \
        --push \
        --file app/Dockerfile \
        .
    
    echo_success "后端镜像构建并推送完成"
}

# 构建前端镜像
build_frontend() {
    echo_info "构建前端镜像..."
    
    cd frontend
    docker buildx build \
        --platform ${PLATFORM} \
        --tag ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG} \
        --tag ${DOCKER_REGISTRY}/invoice-audit-web:latest \
        --push \
        --file Dockerfile \
        .
    cd ..
    
    echo_success "前端镜像构建并推送完成"
}

# 清理本地缓存
cleanup() {
    echo_info "清理构建缓存..."
    docker buildx prune -f
    echo_success "清理完成"
}

# 验证推送结果
verify_images() {
    echo_info "验证镜像推送结果..."
    
    echo "后端镜像:"
    docker buildx imagetools inspect ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG}
    
    echo ""
    echo "前端镜像:"
    docker buildx imagetools inspect ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG}
    
    echo_success "镜像验证完成"
}

# 生成部署信息
generate_deploy_info() {
    echo_info "生成部署信息..."
    
    cat > deploy-info.txt << EOF
=== Docker镜像部署信息 ===

构建时间: $(date)
镜像标签: ${IMAGE_TAG}
目标平台: ${PLATFORM}

镜像信息:
- 后端: ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG}
- 前端: ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG}

VPS部署命令:
export DOCKER_REGISTRY=${DOCKER_REGISTRY}
export IMAGE_TAG=${IMAGE_TAG}
docker-compose pull
docker-compose up -d

镜像大小:
EOF

    echo "$(docker buildx imagetools inspect ${DOCKER_REGISTRY}/invoice-audit-api:${IMAGE_TAG} --format '{{.Manifest.MediaType}} {{.Manifest.Size}}')" >> deploy-info.txt
    echo "$(docker buildx imagetools inspect ${DOCKER_REGISTRY}/invoice-audit-web:${IMAGE_TAG} --format '{{.Manifest.MediaType}} {{.Manifest.Size}}')" >> deploy-info.txt
    
    echo_success "部署信息已保存到 deploy-info.txt"
}

# 主函数
main() {
    echo_info "开始构建和推送Docker镜像..."
    echo_info "目标平台: ${PLATFORM} (适用于x86 VPS)"
    
    check_requirements
    check_docker_login
    confirm_config
    setup_buildx
    
    echo_info "开始构建镜像..."
    build_backend
    build_frontend
    
    cleanup
    verify_images
    generate_deploy_info
    
    echo_success "所有镜像构建和推送完成!"
    echo_info "可以在VPS上运行以下命令部署:"
    echo_warning "export DOCKER_REGISTRY=${DOCKER_REGISTRY}"
    echo_warning "export IMAGE_TAG=${IMAGE_TAG}"
    echo_warning "docker-compose pull && docker-compose up -d"
}

# 显示帮助信息
show_help() {
    echo "用法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  -r, --registry    Docker仓库地址 (默认: your-dockerhub-username)"
    echo "  -t, --tag         镜像标签 (默认: latest)"
    echo "  -h, --help        显示帮助信息"
    echo ""
    echo "环境变量:"
    echo "  DOCKER_REGISTRY   Docker仓库地址"
    echo "  IMAGE_TAG         镜像标签"
    echo ""
    echo "示例:"
    echo "  $0 -r myusername -t v1.0.0"
    echo "  DOCKER_REGISTRY=myusername IMAGE_TAG=v1.0.0 $0"
}

# 解析命令行参数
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

# 运行主函数
main