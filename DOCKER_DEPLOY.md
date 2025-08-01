# 发票OCR审计系统 - Docker部署指南

## 部署概览

本系统已优化为使用Docker镜像部署方案，支持从本地ARM64环境构建并推送到DockerHub，然后在x86 VPS上拉取部署。

## 部署架构

```
本地开发环境 (ARM64)    →    DockerHub    →    VPS生产环境 (x86)
     │                           │                    │
  ┌─────────┐                ┌─────────┐          ┌─────────┐
  │构建镜像  │    推送        │镜像仓库  │   拉取    │运行服务  │
  │跨平台   │─────────────→  │存储     │─────────→│部署     │
  └─────────┘                └─────────┘          └─────────┘
```

## 快速开始

### 1. 本地构建和推送镜像

```bash
# 设置你的DockerHub用户名
export DOCKER_REGISTRY=your-dockerhub-username

# 登录DockerHub
docker login

# 构建并推送镜像 (支持跨平台构建)
./scripts/build-and-push.sh -r your-dockerhub-username -t v1.0.0
```

### 2. VPS部署

```bash
# 上传项目文件到VPS
scp -r . user@your-vps:/path/to/project

# SSH登录VPS
ssh user@your-vps

# 进入项目目录
cd /path/to/project

# 配置环境变量
cp .env.template .env
vim .env  # 填写你的API密钥等配置

# 一键部署
./scripts/deploy.sh -r your-dockerhub-username -t v1.0.0
```

## 详细部署步骤

### 本地环境准备

1. **检查Docker环境**
   ```bash
   docker --version
   docker buildx version
   ```

2. **配置Docker Buildx**
   ```bash
   # 创建多平台构建器
   docker buildx create --name multiarch --use --platform linux/amd64,linux/arm64
   docker buildx inspect --bootstrap
   ```

### 构建镜像

构建脚本 `scripts/build-and-push.sh` 支持以下功能：

- ✅ 跨平台构建 (ARM64 → x86)
- ✅ 多阶段构建优化
- ✅ 自动推送到DockerHub
- ✅ 镜像大小优化
- ✅ 安全性增强

**使用方法：**
```bash
# 基本用法
./scripts/build-and-push.sh -r username -t latest

# 指定版本标签
./scripts/build-and-push.sh -r username -t v1.0.0

# 使用环境变量
export DOCKER_REGISTRY=username
export IMAGE_TAG=v1.0.0
./scripts/build-and-push.sh
```

### VPS部署

部署脚本 `scripts/deploy.sh` 支持以下功能：

- ✅ 自动环境检查
- ✅ 镜像拉取和更新
- ✅ 服务健康检查
- ✅ 自动备份数据
- ✅ 错误回滚

**使用方法：**
```bash
# 基本部署
./scripts/deploy.sh -r username -t v1.0.0

# 无确认部署
./scripts/deploy.sh -r username -t v1.0.0 --no-confirm

# 部署后显示日志
./scripts/deploy.sh -r username -t v1.0.0 --logs
```

## 环境配置

### 必需的环境变量

1. **复制配置模板**
   ```bash
   cp .env.template .env
   ```

2. **填写关键配置**
   ```bash
   # Docker镜像配置
   DOCKER_REGISTRY=your-dockerhub-username
   IMAGE_TAG=latest

   # 大模型API密钥 (必需)
   LLM_API_KEY=your-api-key-here

   # 推荐使用阿里云灵积
   QWEN_API_URL=https://dashscope.aliyuncs.com/api/v1
   TONGYI_API_URL=https://dashscope.aliyuncs.com/api/v1
   ```

### 可选配置

- **性能调优**: 工作进程数、连接池大小
- **安全配置**: JWT密钥、CORS设置
- **监控配置**: Grafana密码、指标收集
- **SSL配置**: HTTPS证书路径

## 服务访问

部署完成后，可通过以下地址访问：

- **前端界面**: http://your-vps-ip:8080
- **后端API**: http://your-vps-ip:8000
- **API文档**: http://your-vps-ip:8000/docs
- **MinIO控制台**: http://your-vps-ip:9001
- **Nginx代理**: http://your-vps-ip (如果启用)

## 系统优化

### Dockerfile优化

1. **多阶段构建**: 减小最终镜像大小
2. **非root用户**: 提升安全性
3. **健康检查**: 自动服务监控
4. **层缓存优化**: 加速构建过程

### Nginx配置优化

1. **安全头**: XSS、CSRF防护
2. **请求限制**: 防止API滥用
3. **Gzip压缩**: 减少带宽使用
4. **缓存设置**: 提升响应速度
5. **SSL支持**: HTTPS加密传输

### Docker Compose优化

1. **健康检查**: 服务自动重启
2. **资源限制**: 防止资源滥用
3. **网络隔离**: 提升安全性
4. **数据持久化**: 防止数据丢失

## 常见问题

### 构建问题

1. **跨平台构建失败**
   ```bash
   # 重新创建构建器
   docker buildx rm multiarch
   docker buildx create --name multiarch --use --platform linux/amd64,linux/arm64
   ```

2. **镜像推送失败**
   ```bash
   # 检查登录状态
   docker login
   # 检查仓库权限
   docker push username/test:latest
   ```

### 部署问题

1. **服务启动失败**
   ```bash
   # 查看服务日志
   docker-compose logs backend
   docker-compose logs frontend
   ```

2. **健康检查失败**
   ```bash
   # 检查服务状态
   docker-compose ps
   curl -f http://localhost:8000/health
   ```

### 性能问题

1. **响应缓慢**
   - 检查CPU/内存使用率
   - 优化大模型API调用
   - 调整工作进程数

2. **内存不足**
   - 增加VPS内存
   - 优化镜像大小
   - 限制容器资源使用

## 维护操作

### 更新部署

```bash
# 构建新版本
./scripts/build-and-push.sh -r username -t v1.1.0

# VPS上更新
export IMAGE_TAG=v1.1.0
docker-compose pull
docker-compose up -d
```

### 数据备份

```bash
# 备份数据库
cp data/db/invoices.db backup/invoices_$(date +%Y%m%d).db

# 备份MinIO数据
tar -czf backup/minio_$(date +%Y%m%d).tar.gz data/minio/
```

### 监控日志

```bash
# 查看实时日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f frontend
```

## 安全建议

1. **更改默认密码**: MinIO、数据库等
2. **启用HTTPS**: 配置SSL证书
3. **网络隔离**: 使用防火墙限制访问
4. **定期更新**: 及时更新镜像和依赖
5. **监控日志**: 关注异常访问

## 性能建议

1. **资源配置**: 
   - 最低：2核4GB
   - 推荐：4核8GB+

2. **网络带宽**: 10Mbps+ (大模型API调用)

3. **存储空间**: 50GB+ (用户数据和日志)

## 技术支持

如遇到问题，请检查：

1. **系统日志**: `docker-compose logs`
2. **健康检查**: `curl http://localhost:8000/health`
3. **环境配置**: 检查 `.env` 文件
4. **网络连接**: 确保可访问大模型API

所有配置文件和脚本都经过生产环境优化，支持快速部署和稳定运行。