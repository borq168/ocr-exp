# VPS快速部署指南

## 一键部署步骤

### 1. 准备工作
确保VPS已安装Docker和Docker Compose:
```bash
# 安装Docker
curl -fsSL https://get.docker.com | bash

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. 配置环境变量
```bash
# 复制配置模板
cp .env.vps .env

# 编辑配置文件（最重要的是设置LLM_API_KEY）
nano .env
```

**必需修改的配置：**
- `LLM_API_KEY`: 设置你的大模型API密钥
- `HTTP_PORT`: 如果8080端口被占用，修改为其他端口

### 3. 检查端口冲突
```bash
./check-ports.sh
```

### 4. 一键部署
```bash
./deploy-vps.sh
```

## 配置说明

### 端口配置
- `HTTP_PORT=8080`: 对外服务端口（避免80端口冲突）
- `MINIO_API_PORT=9000`: MinIO存储API端口
- `MINIO_CONSOLE_PORT=9001`: MinIO管理控制台端口
- `REDIS_PORT=6379`: Redis数据库端口

### API密钥配置
系统使用**OpenAI兼容API格式**，支持多种服务：

**SiliconFlow（默认，推荐）：**
```bash
LLM__API_KEY=sk-your-siliconflow-key
LLM__BASE_URL=https://api.siliconflow.cn/v1
LLM__VISION_MODEL=Qwen/Qwen2.5-VL-72B-Instruct
LLM__TEXT_MODEL=Qwen/Qwen3-32B
```

**DeepSeek：**
```bash
LLM__API_KEY=sk-your-deepseek-key
LLM__BASE_URL=https://api.deepseek.com/v1
LLM__VISION_MODEL=deepseek-vl-7b-chat
LLM__TEXT_MODEL=deepseek-chat
```

**OpenAI官方：**
```bash
LLM__API_KEY=sk-your-openai-key
LLM__BASE_URL=https://api.openai.com/v1
LLM__VISION_MODEL=gpt-4-vision-preview
LLM__TEXT_MODEL=gpt-4
```

**智谱清言：**
```bash
LLM__API_KEY=your-zhipu-key
LLM__BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM__VISION_MODEL=glm-4v
LLM__TEXT_MODEL=glm-4
```

## 访问应用

部署成功后，通过以下地址访问：

- **前端界面**: `http://YOUR_VPS_IP:8080`
- **API文档**: `http://YOUR_VPS_IP:8080/docs`
- **MinIO控制台**: `http://YOUR_VPS_IP:9001`
  - 用户名: `admin`
  - 密码: `admin123456`

## 常用命令

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
docker-compose logs -f frontend

# 重启服务
docker-compose restart

# 停止服务
docker-compose down

# 更新服务
docker-compose pull && docker-compose up -d
```

## 故障排除

### 1. 端口被占用
运行端口检查脚本找出冲突：
```bash
./check-ports.sh
```

修改 `.env` 文件中的端口配置，或停止占用端口的服务。

### 2. API密钥错误
检查 `.env` 文件中的 `LLM_API_KEY` 是否正确设置。

### 3. 服务启动失败
查看具体错误日志：
```bash
docker-compose logs backend
```

### 4. 前端无法访问后端
- 检查防火墙是否开放相应端口
- 确认所有服务都正常运行
- 检查nginx代理配置

## 网络配置优势

- ✅ **无CORS问题**: 前端通过相对路径访问API
- ✅ **统一入口**: 所有请求通过nginx代理
- ✅ **端口灵活**: 可配置端口避免冲突
- ✅ **内网通信**: 服务间通过Docker网络通信
- ✅ **安全加固**: nginx提供安全头和限流

## 生产环境建议

1. **修改默认密码**: 更改MinIO和系统默认密码
2. **配置HTTPS**: 申请SSL证书，启用HTTPS
3. **设置防火墙**: 只开放必要的端口
4. **定期备份**: 备份数据库和MinIO数据
5. **监控日志**: 定期查看应用和nginx日志