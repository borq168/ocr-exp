#!/bin/bash
# UV环境管理脚本

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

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

# 检查UV是否安装
check_uv() {
    if ! command -v uv &> /dev/null; then
        print_error "UV未安装，正在安装..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        export PATH="$HOME/.cargo/bin:$PATH"
        source $HOME/.cargo/env
        print_success "UV安装完成"
    else
        print_status "UV已安装: $(uv --version)"
    fi
}

# 创建开发环境
setup_dev() {
    print_status "设置开发环境..."
    
    # 检查UV
    check_uv
    
    # 创建虚拟环境
    print_status "创建虚拟环境..."
    uv venv --python 3.11
    
    # 激活虚拟环境提示
    print_warning "请运行以下命令激活虚拟环境:"
    echo "source .venv/bin/activate  # Linux/Mac"
    echo "# 或"
    echo ".venv\\Scripts\\activate     # Windows"
    
    # 安装开发依赖
    print_status "安装开发依赖..."
    uv sync --dev
    
    # 创建必要目录
    print_status "创建项目目录..."
    mkdir -p data/{db,minio,redis} logs tests docs
    
    # 复制环境配置
    if [ -f ".env.example" ] && [ ! -f ".env" ]; then
        cp .env.example .env
        print_success "已创建.env配置文件"
    fi
    
    # 安装pre-commit钩子
    print_status "安装Git钩子..."
    uv run pre-commit install
    
    print_success "开发环境设置完成！"
    echo
    echo "快速开始:"
    echo "  uv run python app/cli.py dev      # 启动开发服务器"
    echo "  uv run python app/cli.py test     # 运行测试"
    echo "  uv run python app/cli.py lint     # 代码检查"
}

# 生产环境安装
setup_prod() {
    print_status "设置生产环境..."
    
    check_uv
    
    # 创建虚拟环境
    uv venv --python 3.11
    
    # 只安装生产依赖
    print_status "安装生产依赖..."
    uv sync --no-dev
    
    # 添加生产依赖
    uv add gunicorn prometheus-client
    
    print_success "生产环境设置完成！"
}

# 更新依赖
update_deps() {
    print_status "更新项目依赖..."
    
    # 更新lockfile
    uv lock --upgrade
    
    # 同步依赖
    uv sync
    
    print_success "依赖更新完成！"
}

# 清理环境
clean() {
    print_status "清理项目环境..."
    
    # 删除虚拟环境
    if [ -d ".venv" ]; then
        rm -rf .venv
        print_success "虚拟环境已删除"
    fi
    
    # 清理缓存
    rm -rf __pycache__ .pytest_cache .mypy_cache .coverage htmlcov
    find . -name "*.pyc" -delete
    find . -name "__pycache__" -type d -exec rm -rf {} +
    
    print_success "环境清理完成！"
}

# 显示帮助
show_help() {
    echo "UV环境管理脚本"
    echo
    echo "用法: $0 [命令]"
    echo
    echo "命令:"
    echo "  dev        设置开发环境"
    echo "  prod       设置生产环境"
    echo "  update     更新依赖"
    echo "  clean      清理环境"
    echo "  help       显示帮助"
    echo
    echo "示例:"
    echo "  $0 dev     # 设置开发环境"
    echo "  $0 clean   # 清理环境"
}

# 主程序
main() {
    case "${1:-help}" in
        "dev")
            setup_dev
            ;;
        "prod")
            setup_prod
            ;;
        "update")
            update_deps
            ;;
        "clean")
            clean
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

main "$@"