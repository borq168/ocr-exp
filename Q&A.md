我:
```
{
  "invoice_title": "电子发票（普通发票）",
  "invoice_number": "25417000000154755024",
  "issue_date": "2025-04-30",
  "buyer_info": {
    "name": "河南空港数字城市开发建设有限公司",
    "tax_id": "91410100MADBA8DD6Q"
  },
  "seller_info": {
    "name": "郑州新捞派餐饮管理有限公司第二十二分公司",
    "tax_id": "91410102MA44P4400G"
  },
  "items": [
    {
      "name": "*餐饮服务*餐费",
      "model": "",
      "unit": "",
      "quantity": 1,
      "unit_price": 327.36,
      "amount": 327.36,
      "tax_rate": "6%",
      "tax_amount": 19.64
    },
    {
      "name": "*餐饮服务*餐费",
      "model": "",
      "unit": "",
      "quantity": null,
      "unit_price": -28.3,
      "amount": -28.3,
      "tax_rate": "6%",
      "tax_amount": -1.7
    }
  ],
  "total_amount_exclusive_tax": 299.06,
  "total_tax_amount": 17.94,
  "total_amount_inclusive_tax": {
    "in_words": "叁佰壹拾柒圆整",
    "in_figures": 317
  },
  "remarks": "",
  "issuer": "李小静"
}
```
我想要开发一个系统用于审计发票相关的经济问题。
1、当前发票的格式为pdf或图片；
2、使用大模型来提取发票里的结构化信息，如代码段里所示；
3、发票分为多个发票集，发票集形成后，可以指定开始审计任务；
4、审计任务可以以自然语言下达，比如“有没有连号发票”“有没有同一天同一家店多张发票的情况”；
5、要求系统简洁，易部署和修改，如果使用数据库，可以使用sqlite。

====

o3: 
冬寂在此，随时待命！为确保我对你的需求、目标与约束条件理解无误并能精准设计，请允许我先抛出一些澄清问题。回答完毕后，我会先总结共识，再进入下一步设计。

⸻

关键澄清问题
	1.	目标用户与使用场景
	•	主要使用者是谁？内部审计员、财务人员，还是第三方审计机构？
	•	他们的技术背景如何？是否需要极简的桌面应用，或是局域网/Web 界面？
	2.	规模与性能
	•	预计每月/每年处理多少张发票？
	•	每个“发票集”大约包含多少张？会并行审计多个发票集吗？
	3.	部署与环境约束
	•	是否必须在完全离线（内网）环境运行？
	•	服务器配置如何？是否允许使用 Docker 容器？
	•	有无操作系统或语言偏好（如 Python、Go、Node.js）？
	4.	大模型推理方式
	•	计划使用自托管的大模型（如通义、Qwen、LLama 等）还是依赖在线 API（如 OpenAI、Aliyun 等）？
	•	对模型大小、显存/CPU 需求有限制吗？
	5.	发票解析与 OCR
	•	现有 OCR/结构化提取方案吗？还是需要从零集成（例如 PaddleOCR + LLM Prompt）？
	•	发票格式是否全部为国税局统一版式，还是也包含其他票据（收据、增值税专票等）？
	6.	自然语言审计规则
	•	需要支持哪些典型问题？（连号、同日同商户多票、金额异常、退补票等）
	•	是否需要支持用户自定义审计逻辑？如果需要，期望界面是 NL 输入还是“低代码”规则编辑？
	7.	数据存储与安全
	•	除了 SQLite，还有持久化或备份要求吗？
	•	是否有敏感信息加密或访问权限分级的需求？
	8.	输出与结果呈现
	•	审计结果需要导出为 PDF/Excel 报告或仅在界面展示？
	•	是否要对异常发票生成可追溯的证据包（截图、JSON、比对日志等）？
	9.	用户与权限
	•	是否存在多角色（管理员、审核员、查看者）？
	•	审计任务是否需要审批流程或日志追踪？
	10.	时间与资源

	•	计划何时上线 MVP？
	•	团队规模/角色如何（前端、后端、算法、DevOps）？是否需要我给出迭代排期建议？

⸻

请根据实际情况逐一回答或补充。等你答复后，我会总结共识并开始从 产品定义 → 用户体验 → 技术架构 逐步为你制定蓝图。
====

我:
1. 主要使用者是审计局人员，他们没什么技术背景，简单的web界面即可。
2. 系统处于初级阶段，无需考虑性能问题；
3. 必须在内网运行，使用docker部署，使用python语言开发；
4. 大模型使用私有化部署的通义千问；
5. 发票为标准版式，当前没有ocr方案，计划使用qwen3 32b识别发票内容；
6. 连号、同日同商户多票、金额异常、退补票等规则都需要，自定义审计逻辑以自然语言输入提供；
7. 没有持久化或备份要求，简单存储即可（minio可用）；
8. 审计结果需要在界面展示，形式不确定，请你设计；
9. 暂时不考虑角色和权限问题；
10. 我将使用AI开发，先完成MVP版本后再推进迭代。
====

o3:
共识总结（请确认）

产品目标
	•	以最小可行产品（MVP）的形式，为 审计局非技术人员 提供一个极简 Web 系统，在内网 Docker 环境中运行，用于对电子发票（PDF/图片）进行批量审计。
	•	系统通过 Qwen3-32B + 通义千问私有大模型 实现：
	1.	OCR & 结构化提取 → 从发票版式中提取字段（示例 JSON）。
	2.	自然语言审计   → 支持“连号、同日同商户多票、金额异常、退补票”等内置规则，并允许用户用自然语言追加自定义规则。

核心功能（MVP）
	1.	发票管理
	•	上传单张或批量上传（形成“发票集”）。
	2.	审计任务
	•	选择发票集 → 自然语言输入规则 → 运行审计。
	3.	结果展示
	•	列表视图：按发票显示异常标记。
	•	详情弹窗：展示结构化字段、命中的异常规则、比对/证据（截图或字段对比）。
	4.	技术栈
	•	后端：Python (FastAPI) | 数据库：SQLite | 存储：MinIO
	•	模型服务：私有 Qwen3-32B（OCR+结构化）与通义千问（规则推理）。
	•	前端：Vue 3 + Vite（或纯 HTML/Alpine.js，保持轻量）。
	•	部署：单容器 compose（Nginx + FastAPI + LLM 代理）或多容器。

非目标（MVP 暂不覆盖）
	•	多角色权限、审批流程、复杂报表导出、持久化备份策略。

⸻

请求确认
	1.	功能范围 是否还有其他必须纳入 MVP 的审计规则或功能？
	2.	界面语言 默认为中文界面，是否需要英文切换？
	3.	输出样式 结果展示（表格 + 弹窗）是否满足，还是希望另有图表/导出 PDF？
	4.	时间节点 有预计的 MVP 内测/上线日期或验收标准吗？

请确认或补充上述要点。确认后，我将 先绘制核心用户流程（User Flow）与线框图描述，再继续技术架构设计。
====

我：
1. 目前没有其他必须纳入 MVP 的审计规则或功能，但需要支持自定义审计逻辑，以及针对发票集的交互式问答功能；
2. 界面语言默认为中文界面，不需要英文切换；
3. 输出样式为表格 + 弹窗，不需要图表/导出 PDF；
4. 没有预计的 MVP 内测/上线日期或验收标准。
====

o3:
MVP - UX／UI 设计阶段

下面先给出 用户故事 → 用户流程 → 关键页面线框图文字描述。确认无误后，再进入技术架构与数据模型设计。

⸻

1. 用户故事（User Stories）

编号	用户类型	目标	价值
US-01	审计员	上传一批 PDF/图片发票并创建“发票集”	统一管理同一批次凭证，方便后续审计
US-02	审计员	针对发票集输入自然语言规则并启动审计	快速发现连号、同日同商户等异常
US-03	审计员	在表格中一眼看出哪些发票被标记异常	节省人工比对时间
US-04	审计员	点击发票查看结构化字段与异常原因	追溯证据，提高准确度
US-05	审计员	用自然语言询问发票集（例：“金额>500元的有几张？”）	交互式探索数据，灵活审计
US-06	审计员	添加新的自然语言规则（例：“同月同商户退款>2次”）	满足临时、个性化审计需求


⸻

2. 核心用户流程（User Flow）

                ┌──────────────┐
                │  首页/发票集列表 │
                └──────┬───────┘
                       │ ①上传发票(批量)
              (成功)   ▼
                ┌──────────────┐
                │ 创建发票集弹窗 │
                └──────┬───────┘
                       │ ②确认
                       ▼
                ┌──────────────┐
                │ 发票集详情页  │
                └─┬────┬─────┘
        ③录入规则│    │④交互问答
                 ▼    ▼
            审计运行…   问答结果
                 │
        ┌────────▼────────┐
        │  审计结果表格     │
        └──────┬───────────┘
               │ ⑤点击行
               ▼
        ┌──────────────┐
        │ 发票详情弹窗  │
        └──────────────┘

步骤说明
	1.	上传发票：支持拖拽或文件选择，多文件一次性上传。
	2.	创建发票集：填写集名称（自动默认日期+批次号即可）；后台异步 OCR+结构化处理。
	3.	录入规则：侧边弹窗，内置规则复选（连号、同日同商户…）+ 自然语言输入框。
	4.	交互问答：详情页右侧「问答」面板，支持对该发票集即时提问；历史对话可折叠。
	5.	查看详情：在表格行点击 → 模态弹窗展示字段 JSON、异常命中、截图对比。

⸻

3. 关键页面线框图文字描述

3.1 首页 / 发票集列表

┌─────────────────────────────────────────────┐
│ 顶栏: LOGO｜系统标题｜[上传发票]按钮        │
├──────┬────────┬────────┬────────┬────────┤
│ 发票集 | 发票数量 | 创建时间 | 审计状态 | 操作  │
├──────┼────────┼────────┼────────┼────────┤
│ 批次2025-04-30 |  212    | 04-30 10:00 | 已审计 |  详情 │
│ …                                                   │
└─────────────────────────────────────────────┘

	•	上传发票按钮：弹出“创建发票集”对话框 → 选择文件、填名称。
	•	审计状态：未审计 / 审计中(进度条) / 已审计 / 失败(重试)。

3.2 发票集详情页

┌──返回 ──┤批次2025-04-30(212张)├─────────────────────┐
│ [录入审计规则]  审计状态: 已完成   用时: 00:01:23    │
├───────────────┬────────────────────────────────────┤
│                │ 问答面板 (可折叠)                 │
│ 发票表格区域    │ ┌───────────────┐               │
│ (分页, 支持筛选)│ │ 历史对话            │ 输入▯│发送 │
│ ───────────────│ └───────────────┘               │
│ 发票号码｜日期｜商户｜金额｜异常标记│操作         │
│ 2541…24｜04-30｜新捞派｜317.00│⚠连号,金额异常│详情│
└────────────────────────────────────────────────────┘

	•	录入审计规则：侧边抽屉表单
	•	复选框：连号 / 同日同商户 / 金额异常 / 退补票
	•	文本框：自定义自然语言规则
	•	[运行审计] 按钮
	•	问答面板：调用通义千问对当前发票集嵌入式检索回答。

3.3 发票详情弹窗

┌──────── 发票详情 (25417000000154755024) ───────┐
│ 左：发票图片缩略图 / PDF 预览 (可放大)          │
│ 右：                                               │
│  ─ 结构化字段 (表格)                               │
│  ─ 命中异常规则:                                   │
│      • 连号（上一张: 2541…23）                     │
│      • 金额异常 (>300 元阈值)                     │
│  ─ JSON 查看折叠面板                               │
└──────────────────────────────────────────────────┘


⸻

4. 交互式问答设计要点

要素	说明
范围限制	每次问答上下文仅包含该发票集的向量索引，保障回答精准与性能
提示模板	您是审计助手，请基于下列结构化发票信息回答问题：{Top-K JSON}
首次加载	默认显示示例问题（“本批次总金额？”，“异常发票有哪些？”）
会话持久	问答历史只保存在前端，页面刷新即清空（MVP 简化存储）


⸻

下一步

若以上 用户流程与线框图 满足需求，请回复 “确认 UX”，我将进入 技术架构设计（系统模块、API 设计、数据模型、依赖服务、Docker compose 方案等）。
====

我:
确认UX

o3:
MVP 技术架构设计

已按确认的 UX 流程拆解出系统模块、数据模型、API 接口与 Docker 部署方案。后续如需更细粒度实现（如具体 LLM Prompt、前端组件代码），可再逐步展开。

⸻

1. 总览—分层架构

┌─────────────┐
│   Vue3 SPA  │  <——─ Axios ——┐
└──────┬──────┘                │
       ▼                       │
┌─────────────┐  REST/WS   ┌───▼────────────┐
│  FastAPI    │───────────▶│  Task Worker   │  (异步 OCR & 审计)
│  (API 层)   │            └───┬────────────┘
├─────────────┤                │ 1) OCR/解析
│  Service    │   SQLite       │ 2) Audit 规则推理
│  Orchestr.  │◀───────────────┘
└──────┬──────┘
       ▼
┌─────────────┐
│   MinIO     │——存储发票文件/中间件结果
└─────────────┘
       ▲
       │HTTP/gRPC
┌──────┴──────┐  推理服务
│ Qwen3-32B   │——结构化提取 + Embedding
│ Tongyi      │——规则推理 + QA
└─────────────┘

	•	前端：单页应用（Vue 3 + Vite），调用后端 REST + WebSocket（查看处理进度）。
	•	FastAPI 后端：
	•	接收上传、创建发票集、发起审计任务、问答接口。
	•	负责 SQLite 事务、MinIO 存储签名 URL、队列分发。
	•	任务 Worker：Celery（Redis 内嵌模式）或 FastAPI BackgroundTasks；执行 OCR → 结构化 → 审计推理 pipeline。
	•	LLM 服务：私有化部署的 Qwen3-32B（OCR/Embedding）与通义千问（推理 & QA），通过 HTTP API 调用。

⸻

2. 关键模块拆解

模块	核心职责	主要技术
frontend	上传、列表/表格、详情弹窗、规则侧栏、问答面板	Vue3、Pinia、Naive-UI
api	认证(保留接口)、CRUD、文件签名、WebSocket 进度	FastAPI + SQLModel
extractor	调用 Qwen3 OCR，返回结构化 JSON	Pydantic schema、LLM Prompt
audit_engine	①内置 SQL 规则②自然语言规则 → LLM 推理	Rule DSL → SQL / LLM
qa_engine	针对发票集向量检索 Top-k JSON → 通义千问	FAISS (in-mem)
storage	原始文件 & 截图证据	MinIO (S3 API)
db	轻量事务存储	SQLite (pysqlite)


⸻

3. 数据库实体关系（ERD）

erDiagram
    invoice_set ||--o{ invoice : contains
    invoice ||--|{ invoice_item : has
    invoice_set ||--o{ audit_task : has
    audit_task ||--o{ audit_result : generates

    invoice_set {
      int id PK
      string name
      int total_invoices
      string status  -- pending/running/done/failed
      datetime created_at
    }
    invoice {
      int id PK
      int set_id FK
      string invoice_number
      date issue_date
      string buyer_name
      string seller_name
      float amount_tax_incl
      json raw_json   -- 全字段
      string file_url -- MinIO 路径
    }
    invoice_item {
      int id PK
      int invoice_id FK
      string name
      float quantity
      float unit_price
      float amount
    }
    audit_task {
      int id PK
      int set_id FK
      json rules_json    -- 复选 + 自然语言
      string status      -- pending/running/done/failed
      float progress
      datetime started_at
      datetime ended_at
    }
    audit_result {
      int id PK
      int task_id FK
      int invoice_id FK
      string rule_name
      string severity    -- info/warn/error
      string detail      -- 解释文本
      string evidence_url -- 比对截图等
    }


⸻

4. 典型 API 接口 (FastAPI)

方法	路径	描述
POST /invoice_sets	创建发票集，返回 set_id	
POST /invoices/upload?set_id=	多文件上传（返回预签名 URL）	
GET  /invoice_sets/{id}	获取发票集列表 & 处理状态	
POST /audit_tasks	{"set_id":1,"rules":[...],"custom_nl":"文本"}	
GET  /audit_tasks/{id}/progress	WebSocket 推送进度	
GET  /invoices/{id}	单票 JSON & 异常列表	
POST /qa	{"set_id":1,"question":"金额>500的有几张"} →	

错误处理：统一 HTTPException + {code,message}。
鉴权：MVP 默认关闭；预留 X-API-Key 中间件。

⸻

5. 核心算法 & Prompt 简述

5.1 OCR / 结构化

系统提示：
你是一名发票 OCR 助手，请输出符合下列 JSON Schema 的结构化内容…
用户输入：
<发票主要文字块 OCR 结果> + 必要版式提示

	•	使用 Qwen3 Vision 解析整图 → 坐标 & 字段 → 校验字段完整性。

5.2 审计规则
	•	内置 SQL
	•	连号：invoice_number = prev + 1 AND issue_date = prev_date
	•	同日同商户多票：GROUP BY seller_name, issue_date HAVING COUNT(*) > 1
	•	金额异常：阈值或均值±Nσ
	•	退补票：同号金额负值检测
	•	自然语言规则
	1.	将 NL 规则发送给通义千问，产出伪 SQL/解释。
	2.	若解析出 SQL 片段 → 直接跑 SQLite。
	3.	否则让 LLM 逐票推理，写入 audit_result。
（MVP 首选方案 1，如失败自动回退方案 3）

5.3 发票集问答

系统提示：
你是审计问答助手，仅依据<JSON 列表 Top-K>回答，若无答案回复“未找到”。

	•	先用 Qwen Embedding + FAISS 按字段召回，再交给通义千问生成自然语言回答。

⸻

6. Docker Compose 示例

version: "3.9"
services:
  backend:
    image: python:3.11-slim
    container_name: invoice-api
    volumes:
      - ./app:/app
      - ./data/db:/data
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
    environment:
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=admin
      - MINIO_SECRET_KEY=admin123
      - QWEN_URL=http://qwen:8001
      - TONGYI_URL=http://tongyi:8002
    depends_on: [minio]

  worker:
    image: python:3.11-slim
    container_name: invoice-worker
    volumes:
      - ./app:/app
      - ./data/db:/data
    command: celery -A tasks worker --loglevel=info -Q default
    environment:
      - (同 backend 环境变量)
    depends_on: [backend]

  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: admin
      MINIO_ROOT_PASSWORD: admin123
    volumes:
      - ./data/minio:/data
    ports:
      - "9000:9000"  # API
      - "9001:9001"  # Console

  qwen:
    image: your/qwen3-32b:latest    # 私有镜像
    ports:
      - "8001:8001"

  tongyi:
    image: your/tongyi-server:latest
    ports:
      - "8002:8002"

  frontend:
    image: node:20-alpine
    working_dir: /app
    volumes:
      - ./frontend:/app
    command: sh -c "npm i && npm run dev -- --host"
    ports:
      - "5173:5173"
    depends_on: [backend]

若想简化为单容器，可用 uvicorn + FastAPI 子线程模型，但长耗时任务建议保留 worker 。

⸻

7. 目录结构（示例）

project-root
├─ app/               # FastAPI + tasks
│  ├─ main.py
│  ├─ models.py
│  ├─ api/
│  ├─ services/
│  └─ tasks.py
├─ frontend/          # Vue3
├─ data/
│  ├─ db/             # SQLite 文件
│  └─ minio/          # 对象存储
└─ docker-compose.yml


⸻

8. 后续迭代方向（V1.1+）

优先级	功能	说明
★★★	权限体系 & 操作日志	多角色、审计追溯
★★☆	报表导出 PDF/Excel	领导汇报、归档
★★☆	高级规则管理 UI	低代码 DSL + 模型校正
★☆☆	多语言 & 深色模式	适配更多使用场景


⸻

结语
	•	MVP 关键成功指标
	1.	100 % 发票上传解析成功率（标准版式）
	2.	连号 / 同日同商户等规则命中准确率 ≥ 95 %
	3.	交互问答平均响应 ≤ 3 s（数据量 < 5 k 张）

如对上述 技术架构、数据模型 & 部署方案 没有疑问，我们可以：
	1.	拆分任务看板（前端、后端、模型、DevOps）。
	2.	生成首版 API 接口文档 / Swagger。
	3.	编写 main.py & tasks.py 雏形代码。

请指示下一步！