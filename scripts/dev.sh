#!/bin/bash
# 开发环境快速启动脚本

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查依赖
check_dependencies() {
    print_status "检查依赖..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    # 检查uv
    if ! command -v uv &> /dev/null; then
        print_warning "uv未安装，正在安装..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        export PATH="$HOME/.cargo/bin:$PATH"
    fi
    
    print_success "依赖检查完成"
}

# 环境设置
setup_env() {
    print_status "设置开发环境..."
    
    # 创建必要目录
    mkdir -p data/{db,minio,redis} logs temp
    
    # 复制环境配置
    if [ -f ".env.example" ] && [ ! -f ".env" ]; then
        cp .env.example .env
        print_success "已创建.env配置文件"
        print_warning "请编辑.env文件，设置你的LLM API密钥"
    fi
    
    # Python虚拟环境
    if [ ! -d ".venv" ]; then
        print_status "创建Python虚拟环境..."
        uv venv --python 3.11
    fi
    
    # 安装Python依赖
    print_status "安装Python依赖..."
    uv sync --dev
    
    print_success "环境设置完成"
}

# 启动中间件服务
start_middleware() {
    print_status "启动中间件服务..."
    
    # 启动基础服务
    docker-compose -f docker-compose.dev.yml up -d minio redis
    
    # 等待服务启动
    sleep 3
    
    # 检查服务状态
    if docker-compose -f docker-compose.dev.yml ps | grep -q "Up"; then
        print_success "中间件服务启动成功"
    else
        print_error "中间件服务启动失败"
        exit 1
    fi
}

# 启动开发工具（可选）
start_dev_tools() {
    print_status "启动开发工具..."
    docker-compose -f docker-compose.dev.yml --profile dev-tools up -d
    print_success "开发工具启动完成"
}

# 启动应用服务
start_app() {
    print_status "准备启动应用服务..."
    
    print_success "环境准备完成！"
    echo
    echo "请在不同终端窗口中运行以下命令："
    echo
    echo "1. 启动后端服务："
    echo "   source .venv/bin/activate"
    echo "   uv run python app/cli.py dev"
    echo
    echo "2. 启动前端服务："
    echo "   cd frontend"
    echo "   npm install"
    echo "   npm run dev"
    echo
    echo "访问地址："
    echo "  前端: http://localhost:5173"
    echo "  后端: http://localhost:8000"
    echo "  API文档: http://localhost:8000/docs"
    echo "  MinIO控制台: http://localhost:9001 (admin/admin123456)"
    echo "  Redis管理: http://localhost:8081 (如果启用了开发工具)"
}

# 停止服务
stop_services() {
    print_status "停止所有服务..."
    docker-compose -f docker-compose.dev.yml down
    print_success "服务已停止"
}

# 查看服务状态
show_status() {
    print_status "服务状态："
    docker-compose -f docker-compose.dev.yml ps
    
    echo
    print_status "服务地址："
    echo "  MinIO控制台: http://localhost:9001"
    echo "  Redis: localhost:6379"
    if docker-compose -f docker-compose.dev.yml ps | grep -q "redis-commander"; then
        echo "  Redis管理: http://localhost:8081"
    fi
    if docker-compose -f docker-compose.dev.yml ps | grep -q "mailhog"; then
        echo "  邮件测试: http://localhost:8025"
    fi
}

# 查看日志
show_logs() {
    service=${1:-""}
    if [ -n "$service" ]; then
        docker-compose -f docker-compose.dev.yml logs -f "$service"
    else
        docker-compose -f docker-compose.dev.yml logs -f
    fi
}

# 重置环境
reset_env() {
    print_warning "重置开发环境将删除所有数据，确认吗？(y/N)"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        print_status "重置环境..."
        docker-compose -f docker-compose.dev.yml down -v
        rm -rf data/ logs/ .venv/
        print_success "环境已重置"
    else
        print_status "取消重置"
    fi
}

# 显示帮助
show_help() {
    echo "开发环境管理脚本"
    echo
    echo "用法: $0 [命令]"
    echo
    echo "命令:"
    echo "  start        启动开发环境（默认）"
    echo "  start-tools  启动开发工具（Redis管理、邮件测试等）"
    echo "  stop         停止所有服务"
    echo "  restart      重启服务"
    echo "  status       查看服务状态"
    echo "  logs [服务]  查看日志"
    echo "  reset        重置环境（删除所有数据）"
    echo "  help         显示帮助"
    echo
    echo "示例:"
    echo "  $0 start          # 启动开发环境"
    echo "  $0 logs minio     # 查看MinIO日志"
    echo "  $0 start-tools    # 启动开发工具"
}

# 主程序
main() {
    case "${1:-start}" in
        "start")
            check_dependencies
            setup_env
            start_middleware
            start_app
            ;;
        "start-tools")
            start_dev_tools
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            stop_services
            sleep 2
            start_middleware
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs "$2"
            ;;
        "reset")
            reset_env
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

main "$@"