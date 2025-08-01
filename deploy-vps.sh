#!/bin/bash

# VPS快速部署脚本
# 用法: ./deploy-vps.sh

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== 发票OCR审计系统 VPS部署脚本 ===${NC}"

# 检查必要的命令
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}错误: $1 未安装，请先安装$1${NC}"
        exit 1
    fi
}

echo "检查必要的依赖..."
check_command docker
check_command docker-compose

# 检查docker权限
if ! docker ps >/dev/null 2>&1; then
    echo -e "${YELLOW}当前用户无法直接使用docker，将使用sudo${NC}"
    DOCKER_CMD="sudo docker-compose"
else
    DOCKER_CMD="docker-compose"
fi

# 检查环境变量配置
if [ ! -f ".env" ]; then
    if [ -f ".env.vps" ]; then
        echo -e "${YELLOW}未找到 .env 文件，使用 .env.vps 模板创建...${NC}"
        cp .env.vps .env
        echo -e "${RED}请编辑 .env 文件，设置你的 LLM_API_KEY 和其他配置${NC}"
        echo -e "${YELLOW}编辑完成后重新运行此脚本${NC}"
        exit 1
    else
        echo -e "${RED}错误: 未找到 .env 配置文件${NC}"
        exit 1
    fi
fi

# 读取环境变量
source .env

# 导出环境变量供docker-compose使用
export $(cat .env | grep -v '^#' | xargs)

# 检查必要的环境变量
if [ -z "$LLM__API_KEY" ] || [ "$LLM__API_KEY" = "your-api-key-here" ]; then
    echo -e "${RED}错误: 请在 .env 文件中设置正确的 LLM__API_KEY${NC}"
    exit 1
fi

# 设置默认端口
HTTP_PORT=${HTTP_PORT:-8080}
MINIO_API_PORT=${MINIO_API_PORT:-9000}
MINIO_CONSOLE_PORT=${MINIO_CONSOLE_PORT:-9001}
REDIS_PORT=${REDIS_PORT:-6379}

echo -e "${BLUE}端口配置:${NC}"
echo "  HTTP服务端口: $HTTP_PORT"
echo "  MinIO API端口: $MINIO_API_PORT"
echo "  MinIO控制台端口: $MINIO_CONSOLE_PORT"
echo "  Redis端口: $REDIS_PORT"

# 端口检查函数
check_port() {
    local port=$1
    local service=$2
    
    if ss -tuln | grep -q ":$port "; then
        echo -e "${RED}警告: 端口 $port ($service) 已被占用${NC}"
        echo "占用端口的进程:"
        ss -tulpn | grep ":$port "
        echo -e "${YELLOW}请修改 .env 文件中的端口配置，或停止占用该端口的服务${NC}"
        return 1
    else
        echo -e "${GREEN}端口 $port ($service) 可用${NC}"
        return 0
    fi
}

echo -e "${BLUE}检查端口占用情况...${NC}"
PORT_CONFLICTS=0

check_port $HTTP_PORT "HTTP服务" || PORT_CONFLICTS=1
check_port $MINIO_API_PORT "MinIO API" || PORT_CONFLICTS=1
check_port $MINIO_CONSOLE_PORT "MinIO控制台" || PORT_CONFLICTS=1
check_port $REDIS_PORT "Redis" || PORT_CONFLICTS=1

if [ $PORT_CONFLICTS -eq 1 ]; then
    echo -e "${RED}发现端口冲突，请解决后重试${NC}"
    exit 1
fi

# 创建必要的目录并设置权限
echo -e "${BLUE}创建数据目录...${NC}"

# 确定数据目录位置
if [ -w "." ]; then
    DATA_DIR="./data"
    echo "使用当前目录的data文件夹"
else
    DATA_DIR="$HOME/invoice-ocr-data"
    echo -e "${YELLOW}当前目录无写权限，使用用户目录: $DATA_DIR${NC}"
fi

# 导出DATA_DIR供docker-compose使用
export DATA_DIR

# 创建目录
mkdir -p "$DATA_DIR"/{db,minio,redis} logs 2>/dev/null || {
    echo -e "${YELLOW}需要sudo权限创建目录...${NC}"
    sudo mkdir -p "$DATA_DIR"/{db,minio,redis} logs
    sudo chown -R $USER:$USER "$DATA_DIR" logs
}

# 停止旧的服务
echo -e "${BLUE}停止旧的服务...${NC}"
$DOCKER_CMD down 2>/dev/null || true

# 构建镜像
echo -e "${BLUE}构建Docker镜像...${NC}"
$DOCKER_CMD build

# 启动服务
echo -e "${BLUE}启动服务...${NC}"
$DOCKER_CMD up -d

# 等待服务启动
echo -e "${BLUE}等待服务启动...${NC}"
sleep 10

# 健康检查
echo -e "${BLUE}检查服务状态...${NC}"
$DOCKER_CMD ps

# 检查服务健康状态
check_service_health() {
    local service_name=$1
    local url=$2
    local max_attempts=10
    local attempt=1
    
    echo -n "检查 $service_name 服务状态..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s --connect-timeout 5 --max-time 10 "$url" > /dev/null 2>&1; then
            echo -e " ${GREEN}✓${NC}"
            return 0
        fi
        echo -n "."
        sleep 3
        attempt=$((attempt + 1))
    done
    
    echo -e " ${RED}✗${NC}"
    return 1
}

echo -e "${BLUE}等待服务完全启动...${NC}"
sleep 15

# 检查各个服务
HEALTH_ISSUES=0

check_service_health "后端API" "http://localhost:$HTTP_PORT/health" || HEALTH_ISSUES=1
check_service_health "前端页面" "http://localhost:$HTTP_PORT/" || HEALTH_ISSUES=1
check_service_health "MinIO控制台" "http://localhost:$MINIO_CONSOLE_PORT/minio/health" || HEALTH_ISSUES=1

if [ $HEALTH_ISSUES -eq 1 ]; then
    echo -e "${YELLOW}警告: 部分服务可能还在启动中，请稍后检查${NC}"
    echo "可以运行以下命令查看日志:"
    echo "  docker-compose logs -f backend"
    echo "  docker-compose logs -f frontend"
else
    echo -e "${GREEN}所有服务启动成功！${NC}"
fi

# 显示访问信息
echo -e "${BLUE}=== 部署完成 ===${NC}"
echo -e "${GREEN}应用访问地址:${NC}"
echo "  前端页面: http://$(hostname -I | awk '{print $1}'):$HTTP_PORT"
echo "  API文档: http://$(hostname -I | awk '{print $1}'):$HTTP_PORT/docs"
echo "  MinIO控制台: http://$(hostname -I | awk '{print $1}'):$MINIO_CONSOLE_PORT"
echo "    用户名: admin"
echo "    密码: admin123456"

echo -e "${BLUE}常用命令:${NC}"
echo "  查看服务状态: docker-compose ps"
echo "  查看日志: docker-compose logs -f [service]"
echo "  停止服务: docker-compose down"
echo "  重启服务: docker-compose restart"
echo "  更新服务: docker-compose pull && docker-compose up -d"

echo -e "${GREEN}部署完成！${NC}"