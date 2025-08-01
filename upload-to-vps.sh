#!/bin/bash

# 代码上传脚本
# 用法: ./upload-to-vps.sh user@vps_ip:/path/to/deploy

if [ $# -eq 0 ]; then
    echo "用法: $0 user@vps_ip:/path/to/deploy"
    echo "例如: $0 root@192.168.1.100:/opt/invoice-ocr"
    exit 1
fi

TARGET=$1
EXCLUDE_FILE=".uploadignore"

echo "准备上传代码到: $TARGET"

# 检查排除文件是否存在
if [ ! -f "$EXCLUDE_FILE" ]; then
    echo "错误: 未找到 $EXCLUDE_FILE 文件"
    exit 1
fi

# 使用rsync上传，排除不需要的文件
echo "开始上传..."
rsync -avz --progress \
    --exclude-from="$EXCLUDE_FILE" \
    --delete \
    ./ "$TARGET/"

echo "上传完成！"
echo ""
echo "下一步在VPS上执行:"
echo "1. cd $(echo $TARGET | cut -d':' -f2)"
echo "2. cp .env.vps .env"
echo "3. nano .env  # 设置LLM_API_KEY"
echo "4. ./deploy-vps.sh"