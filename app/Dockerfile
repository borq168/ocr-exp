# 多阶段构建 - 构建阶段
FROM python:3.11-slim AS builder

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装uv包管理器
RUN pip install uv

# 复制依赖文件（从构建上下文根目录）
COPY requirements.txt .

# 使用uv安装依赖到虚拟环境
RUN uv venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN uv pip install --no-cache -r requirements.txt

# 生产阶段
FROM python:3.11-slim AS production

# 创建非root用户
RUN groupadd -r appuser && useradd -r -g appuser appuser

# 设置工作目录
WORKDIR /app

# 安装运行时系统依赖
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-chi-sim \
    && rm -rf /var/lib/apt/lists/*

# 从构建阶段复制虚拟环境
COPY --from=builder /opt/venv /opt/venv

# 设置Python路径
ENV PATH="/opt/venv/bin:$PATH"

# 复制应用代码 - 保持包结构
COPY app/ app/

# 创建必要目录并设置权限
RUN mkdir -p app/logs app/temp app/data/db && \
    chown -R appuser:appuser /app

# 切换到非root用户
USER appuser

# 设置Python路径以支持相对导入
ENV PYTHONPATH="/app:$PYTHONPATH"

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令 - 使用模块方式启动以支持相对导入
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
