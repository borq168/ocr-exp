# 部署指南

## 概览

发票OCR审计系统现已优化为使用云端大模型API，无需本地部署大模型服务，大幅降低了部署复杂度和资源需求。

## 系统架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Vue3 前端  │────▶│  FastAPI后端 │────▶│  云端AI服务  │
└─────────────┘     └─────────────┘     └─────────────┘
                             │
                    ┌────────┼────────┐
                    ▼        ▼        ▼
              ┌─────────┐ ┌────────┐ ┌─────────┐
              │ SQLite  │ │ MinIO  │ │  Redis  │
              └─────────┘ └────────┘ └─────────┘
```

## 支持的大模型服务

### 1. 阿里云灵积服务（推荐）

- **服务地址**: https://dashscope.aliyuncs.com
- **支持模型**: qwen-vl-max（视觉）、qwen-max（文本）
- **获取API Key**: [灵积控制台](https://dashscope.console.aliyun.com/)

### 2. 百度千帆服务

- **服务地址**: https://aip.baidubce.com
- **支持模型**: ERNIE-Bot 系列
- **获取API Key**: [千帆控制台](https://console.bce.baidu.com/qianfan/)

### 3. 腾讯混元服务

- **服务地址**: https://hunyuan.tencentcloudapi.com
- **支持模型**: 混元系列
- **获取API Key**: [腾讯云控制台](https://console.cloud.tencent.com/)

### 4. OpenAI格式API

- 支持兼容OpenAI格式的任何API服务
- 包括自部署的模型服务

## 部署方式

### 方式一：本地开发（推荐用于调试）

#### 1. 环境准备

```bash
# 安装uv包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh

# 设置项目环境
./scripts/setup-env.sh dev

# 激活虚拟环境
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows
```

#### 2. 配置环境变量

```bash
# 复制配置文件
cp .env.example .env

# 编辑配置文件，设置你的API密钥
nano .env
```

**重要配置项：**

```bash
# 大模型API配置（选择一个服务商）
LLM__API_KEY=your-api-key-here

# 阿里云灵积（推荐）
LLM__QWEN_URL=https://dashscope.aliyuncs.com/api/v1
LLM__TONGYI_URL=https://dashscope.aliyuncs.com/api/v1

# 或百度千帆
# LLM__QWEN_URL=https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop
# LLM__TONGYI_URL=https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop

# 或腾讯混元
# LLM__QWEN_URL=https://hunyuan.tencentcloudapi.com
# LLM__TONGYI_URL=https://hunyuan.tencentcloudapi.com
```

#### 3. 启动中间件服务

```bash
# 启动MinIO和Redis（使用Docker）
docker-compose up -d minio redis

# 检查服务状态
docker-compose ps
```

#### 4. 启动应用服务

```bash
# 启动后端API
uv run python app/cli.py dev

# 新开终端，启动前端
cd frontend
npm install
npm run dev
```

#### 5. 访问应用

- 前端界面: http://localhost:5173
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- MinIO控制台: http://localhost:9001

### 方式二：Docker完整部署（生产环境）

#### 1. 配置环境变量

```bash
# 设置API密钥
export LLM_API_KEY=your-api-key-here
export QWEN_API_URL=https://dashscope.aliyuncs.com/api/v1
export TONGYI_API_URL=https://dashscope.aliyuncs.com/api/v1
```

#### 2. 启动完整服务

```bash
# 启动所有服务
docker-compose up -d

# 启动生产环境（包含Nginx）
docker-compose --profile production up -d

# 启动监控服务（可选）
docker-compose --profile monitoring up -d
```

#### 3. 访问应用

- 生产环境: http://localhost (通过Nginx)
- 开发环境: http://localhost:5173
- 监控面板: http://localhost:3000 (Grafana)

### 方式三：混合部署（推荐用于开发）

中间件服务使用Docker，应用服务本地运行：

```bash
# 1. 启动中间件
docker-compose up -d minio redis

# 2. 本地运行后端
uv run python app/cli.py dev --port 8000

# 3. 本地运行前端
cd frontend && npm run dev
```

## 初始化和配置

### 1. MinIO存储初始化

```bash
# 访问MinIO控制台: http://localhost:9001
# 用户名: admin
# 密码: admin123456

# 创建存储桶 "invoices"（系统会自动创建）
```

### 2. 数据库初始化

```bash
# 数据库会自动创建，也可以手动初始化
uv run python app/cli.py db init
```

### 3. 系统健康检查

```bash
# 检查系统状态
curl http://localhost:8000/health

# 检查配置
curl http://localhost:8000/admin/config/validate
```

## 监控和维护

### 日志管理

```bash
# 查看应用日志
tail -f logs/app.log

# 查看错误日志
tail -f logs/error.log

# 查看审计日志
tail -f logs/audit.log

# Docker服务日志
docker-compose logs -f backend
```

### 性能监控

启用监控服务后可访问：

- Grafana仪表板: http://localhost:3000
- Prometheus指标: http://localhost:9090
- 日志查询: http://localhost:3100

### 数据备份

```bash
# 备份数据库
cp data/db/invoices.db backup/invoices_$(date +%Y%m%d).db

# 备份MinIO数据
tar -czf backup/minio_$(date +%Y%m%d).tar.gz data/minio/

# 自动备份脚本
uv run python app/cli.py backup --auto
```

## 故障排除

### 常见问题

#### 1. API密钥配置错误

```bash
# 检查配置是否正确
uv run python app/cli.py info

# 验证API密钥
curl -H "Authorization: Bearer YOUR_API_KEY" \
  https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation
```

#### 2. 大模型服务调用失败

- 检查网络连接
- 验证API密钥有效性
- 确认服务额度充足
- 查看详细错误日志

#### 3. 文件上传失败

- 检查MinIO服务状态
- 验证存储桶权限
- 确认磁盘空间充足

#### 4. OCR识别效果不佳

- 确保发票图片清晰度
- 检查图片格式支持
- 调整模型参数（temperature等）

### 服务状态检查

```bash
# 检查所有服务
docker-compose ps

# 检查特定服务
docker-compose logs backend

# 重启服务
docker-compose restart backend
```

### 性能优化

```bash
# 查看系统资源使用
uv run python app/cli.py monitor

# 数据库优化
uv run python app/cli.py db optimize

# 清理日志
uv run python app/cli.py clean --logs
```

## 扩展和定制

### 添加新的大模型服务

1. 在 `app/services/ocr.py` 中添加新的API调用方法
2. 在 `app/services/audit.py` 中添加对应的文本API调用
3. 更新配置文件支持新服务的参数

### 自定义审计规则

1. 在 `app/services/audit.py` 中添加新的内置规则
2. 通过自然语言规则描述复杂逻辑
3. 使用管理接口动态配置规则

### 集成外部系统

- 通过REST API集成
- 使用Webhook接收审计结果
- 导出数据到外部数据库

## 安全建议

### 生产环境配置

1. **更改默认密码**: 修改MinIO、数据库等默认密码
2. **HTTPS配置**: 配置SSL证书，启用HTTPS
3. **API密钥安全**: 使用环境变量，不要硬编码密钥
4. **网络隔离**: 使用内网部署，限制外网访问
5. **定期备份**: 设置自动备份策略

### 访问控制

```bash
# 配置Nginx访问限制
# 限制IP访问
# 设置请求频率限制
# 配置基础认证
```

## 系统要求

### 最低配置

- **CPU**: 2核心
- **内存**: 4GB
- **存储**: 20GB
- **网络**: 稳定的互联网连接（调用云端API）

### 推荐配置

- **CPU**: 4核心+
- **内存**: 8GB+
- **存储**: 50GB+
- **网络**: 带宽≥10Mbps

### 软件依赖

- Docker Engine 20.0+
- Docker Compose 2.0+
- Python 3.11+ (本地开发)
- Node.js 18+ (前端开发)
- uv包管理器

## 费用估算

### 大模型API费用（以阿里云灵积为例）

- **qwen-vl-max**: ~0.02元/千tokens
- **qwen-max**: ~0.008元/千tokens
- **月处理1000张发票**: 约20-50元

### 云服务器费用

- **基础配置**: 2核4GB，约100-200元/月
- **推荐配置**: 4核8GB，约200-400元/月

## 获取支持

### 文档和教程

- 项目README: `README.md`
- API文档: `http://localhost:8000/docs`
- 配置说明: `app/config.py`

### 问题反馈

- GitHub Issues: 项目仓库Issues页面
- 技术支持: 联系管理员

### 开发指南

- 代码结构: 查看 `app/` 目录
- 开发工具: 使用 `uv run python app/cli.py --help`
- 测试运行: `uv run python app/cli.py test`
