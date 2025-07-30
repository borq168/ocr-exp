# 发票OCR审计系统

基于大模型的发票OCR识别与智能审计系统，支持批量发票处理、自定义审计规则和交互式问答。

## 系统特性

### 🔍 智能OCR识别

- 支持PDF、JPG、PNG等格式发票
- 基于Qwen3-32B模型的高精度结构化提取
- 自动识别发票号码、金额、商户等关键信息

### 🔒 全面审计功能

- **内置规则**: 连号检查、同日同商户、金额异常、退补票识别
- **自定义规则**: 支持自然语言描述的审计逻辑
- **智能推理**: 基于通义千问的规则解析和执行

### 💬 交互式问答

- 针对发票集的智能问答
- 支持统计分析、异常查询等复杂问题
- 基于向量检索的精准答案生成

### 🚀 易部署架构

- Docker容器化部署
- SQLite轻量级数据库
- MinIO对象存储
- Vue3 + FastAPI现代技术栈

## 技术架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Vue3 前端  │────▶│  FastAPI后端 │────▶│   大模型服务 │
└─────────────┘     └─────────────┘     └─────────────┘
                             │
                    ┌────────┼────────┐
                    ▼        ▼        ▼
              ┌─────────┐ ┌────────┐ ┌─────────┐
              │ SQLite  │ │ MinIO  │ │  Redis  │
              └─────────┘ └────────┘ └─────────┘
```

## 快速开始

### 1. 环境准备

```bash
git clone <repository>
cd invoice-audit-system
cp .env.example .env
mkdir -p data/{db,minio,redis}
```

### 2. 启动服务

```bash
# 启动基础服务
docker-compose up -d minio redis

# 开发模式
cd app && python -m uvicorn main:app --reload
cd frontend && npm run dev

# 生产模式
docker-compose --profile production up -d
```

### 3. 访问系统

- 前端界面: http://localhost:5173
- API文档: http://localhost:8000/docs
- MinIO控制台: http://localhost:9001

## 主要功能

### 发票集管理

- 创建发票集并批量上传发票文件
- 自动OCR识别和结构化存储
- 实时处理状态跟踪

### 审计规则配置

- 选择内置审计规则（连号、同商户等）
- 输入自然语言自定义规则
- 批量执行审计任务

### 结果分析

- 直观的发票列表和异常标记
- 详细的审计结果和证据展示
- 智能问答辅助分析

## 部署说明

详见 [DEPLOYMENT.md](DEPLOYMENT.md)

## 系统要求

- Docker Engine 20.0+
- 内存: 8GB+ (含大模型16GB+)
- 存储: 10GB+
- 私有化大模型服务

## 开发指南

### 后端API

- FastAPI框架，支持自动API文档
- SQLModel数据模型，类型安全
- 异步任务处理，支持大批量数据

### 前端界面

- Vue3 + Vite，现代开发体验
- Naive UI组件库，简洁美观
- Pinia状态管理，响应式数据

### 大模型集成

- OCR服务：Qwen3-32B视觉模型
- 审计推理：通义千问语言模型
- 问答系统：基于embedding的检索增强

- uv run python app/cli.py db health - 检查数据库健康状态
- uv run python app/cli.py db fix - 自动修复常见问题
- uv run python app/cli.py db backup - 备份数据库

## 许可证

MIT License

## 贡献指南

欢迎提交Issue和Pull Request！

---

**注意**: 本系统需要配置私有化部署的大模型服务才能完整运行。
