#!/bin/bash

# 端口检查脚本
# 用法: ./check-ports.sh

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== 端口占用检查 ===${NC}"

# 读取环境变量
if [ -f ".env" ]; then
    source .env
elif [ -f ".env.vps" ]; then
    source .env.vps
fi

# 设置默认端口
HTTP_PORT=${HTTP_PORT:-8080}
MINIO_API_PORT=${MINIO_API_PORT:-9000}
MINIO_CONSOLE_PORT=${MINIO_CONSOLE_PORT:-9001}
REDIS_PORT=${REDIS_PORT:-6379}

# 端口检查函数
check_port() {
    local port=$1
    local service=$2
    
    echo -n "检查端口 $port ($service): "
    
    if command -v ss >/dev/null 2>&1; then
        # 使用 ss 命令
        if ss -tuln | grep -q ":$port "; then
            echo -e "${RED}占用${NC}"
            echo "  占用进程:"
            ss -tulpn | grep ":$port " | sed 's/^/    /'
            return 1
        else
            echo -e "${GREEN}可用${NC}"
            return 0
        fi
    elif command -v netstat >/dev/null 2>&1; then
        # 使用 netstat 命令
        if netstat -tuln | grep -q ":$port "; then
            echo -e "${RED}占用${NC}"
            echo "  占用进程:"
            netstat -tulpn | grep ":$port " | sed 's/^/    /'
            return 1
        else
            echo -e "${GREEN}可用${NC}"
            return 0
        fi
    else
        # 使用 lsof 命令（如果可用）
        if command -v lsof >/dev/null 2>&1; then
            if lsof -i :$port >/dev/null 2>&1; then
                echo -e "${RED}占用${NC}"
                echo "  占用进程:"
                lsof -i :$port | tail -n +2 | sed 's/^/    /'
                return 1
            else
                echo -e "${GREEN}可用${NC}"
                return 0
            fi
        else
            echo -e "${YELLOW}无法检查（缺少检查工具）${NC}"
            return 0
        fi
    fi
}

echo "当前配置的端口:"
echo "  HTTP服务端口: $HTTP_PORT"
echo "  MinIO API端口: $MINIO_API_PORT"
echo "  MinIO控制台端口: $MINIO_CONSOLE_PORT"
echo "  Redis端口: $REDIS_PORT"
echo ""

# 检查所有端口
CONFLICTS=0

check_port $HTTP_PORT "HTTP服务" || CONFLICTS=1
check_port $MINIO_API_PORT "MinIO API" || CONFLICTS=1
check_port $MINIO_CONSOLE_PORT "MinIO控制台" || CONFLICTS=1
check_port $REDIS_PORT "Redis" || CONFLICTS=1

echo ""

if [ $CONFLICTS -eq 1 ]; then
    echo -e "${RED}发现端口冲突！${NC}"
    echo -e "${YELLOW}解决方案:${NC}"
    echo "1. 停止占用端口的服务"
    echo "2. 或者修改 .env 文件中的端口配置"
    echo ""
    echo "建议的替代端口配置:"
    echo "  HTTP_PORT=8081"
    echo "  MINIO_API_PORT=9002"
    echo "  MINIO_CONSOLE_PORT=9003"
    echo "  REDIS_PORT=6380"
    exit 1
else
    echo -e "${GREEN}所有端口都可用，可以开始部署！${NC}"
    exit 0
fi