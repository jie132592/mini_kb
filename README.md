# Mini KB - 企业级知识库系统

> 基于 FastAPI + Vue.js + Qdrant 的 RAG 知识库系统

## 功能特性

- ✅ 用户认证（JWT）+ 多租户隔离
- ✅ 知识库管理（CRUD）
- ✅ 文档上传与解析（支持 txt/md）
- ✅ 向量检索（RAG）
- ✅ AI 对话（基于知识库上下文）
- ✅ 引用追溯（显示参考文档）

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue.js 3 + Element Plus + TypeScript |
| 后端 | FastAPI + SQLAlchemy |
| 数据库 | MySQL 8.0 |
| 向量库 | Qdrant |
| LLM | OpenAI GPT 系列 |
| Embedding | OpenAI text-embedding-3-small |

## 快速部署

### 方式一：Docker 一键部署（推荐）

```bash
# 1. 克隆项目
git clone <repo-url>
cd mini_kb

# 2. 启动依赖服务（MySQL + Qdrant）
docker-compose up -d

# 3. 初始化数据库
# 确保 MySQL 可用后，运行：
python init_db.py

# 4. 初始化向量数据库
python init_qdrant.py

# 5. 启动后端
cd app  # 如果后端代码在 app 目录
pip install -r requirements.txt
python main.py

# 6. 启动前端（新窗口）
cd ui
npm install
npm run dev
```

### 方式二：手动部署

#### 前置条件

- Python 3.11+
- Node.js 18+
- MySQL 8.0
- Qdrant（向量数据库）

#### 1. 启动依赖服务

```bash
# 启动 MySQL
docker run -d --name mini_kb_mysql \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=password \
  -e MYSQL_DATABASE=mini_kb \
  mysql:8.0

# 启动 Qdrant
docker run -d --name mini_kb_qdrant \
  -p 6333:6333 \
  -p 6334:6334 \
  qdrant/qdrant
```

#### 2. 配置环境

创建 `.env` 文件（参考 `.env.example`）：

```env
# 数据库
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=password
DB_NAME=mini_kb

# 向量数据库
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=mini_kb_embeddings

# JWT
SECRET_KEY=your-secret-key-change-in-production

# OpenAI（LLM + Embedding）
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small

# 文档处理
CHUNK_SIZE=500
CHUNK_OVERLAP=50
```

#### 3. 启动后端

```bash
cd mini_kb

# 安装依赖
pip install -r requirements.txt

# 初始化数据库（首次）
python init_db.py

# 初始化向量数据库（首次）
python init_qdrant.py

# 启动服务
python main.py
# 或
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

后端运行在：http://localhost:8000
API 文档：http://localhost:8000/docs

#### 4. 启动前端

```bash
cd ui

# 安装依赖
npm install

# 开发模式
npm run dev

# 生产构建
npm run build
```

前端运行在：http://localhost:3000

---

## 项目结构

```
mini_kb/
├── main.py                 # FastAPI 入口
├── config.py               # 配置管理
├── requirements.txt        # Python 依赖
├── docker-compose.yml      # Docker 部署
├── init_db.py            # 数据库初始化
├── init_qdrant.py        # 向量库初始化
│
├── app/                   # 后端应用
│   ├── api/              # API 路由
│   │   ├── auth.py       # 认证 API
│   │   ├── tenant.py     # 租户 API
│   │   ├── knowledge.py  # 知识库 API
│   │   ├── document.py   # 文档 API
│   │   └── chat.py       # 对话 API
│   │
│   ├── models/           # 数据模型
│   │   ├── tenant.py     # 租户
│   │   ├── user.py       # 用户
│   │   ├── knowledge.py  # 知识库/文档/段落
│   │   └── chat.py       # 对话会话/消息
│   │
│   ├── schemas/          # Pydantic 模型
│   ├── services/         # 业务逻辑
│   ├── core/             # 核心组件（安全）
│   └── utils/            # 工具（向量化、LLM）
│
└── ui/                   # 前端应用
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api/          # API 调用
        ├── views/        # 页面组件
        ├── router/       # 路由配置
        └── styles/       # 样式
```

---

## API 文档

### 认证

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/auth/register` | POST | 注册（创建租户+用户） |
| `/api/auth/login` | POST | 登录 |
| `/api/auth/me` | GET | 获取当前用户 |
| `/api/auth/change-password` | POST | 修改密码 |

### 知识库

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/kb` | GET | 知识库列表 |
| `/api/kb` | POST | 创建知识库 |
| `/api/kb/{id}` | GET | 知识库详情 |
| `/api/kb/{id}` | PUT | 更新知识库 |
| `/api/kb/{id}` | DELETE | 删除知识库 |

### 文档

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/documents/upload/{kb_id}` | POST | 上传文档 |
| `/api/documents/list/{kb_id}` | GET | 文档列表 |
| `/api/documents/{id}` | GET | 文档详情 |
| `/api/documents/{id}` | DELETE | 删除文档 |
| `/api/documents/{id}/parse` | POST | 解析文档（分块+向量化） |

### 对话

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 创建会话 |
| `/api/chat` | GET | 会话列表 |
| `/api/chat/{id}` | GET | 会话详情+消息 |
| `/api/chat/{id}/message` | POST | 发送消息（RAG） |
| `/api/chat/{id}/clear` | POST | 清除历史 |

---

## 使用流程

### 1. 注册/登录

访问 http://localhost:3000，注册账号（自动创建租户）

### 2. 创建知识库

```
登录 → 知识库 → 新建知识库
```

### 3. 上传文档

```
知识库 → 选择知识库 → 文档 → 上传文档（.txt/.md）
```

### 4. 解析文档

```
文档列表 → 点击"解析" → 等待分块+向量化完成
```

### 5. 开始对话

```
对话 → 选择知识库 → 新建会话 → 开始提问
```

---

## 配置说明

### LLM 模型配置

系统支持配置不同的 LLM 和 Embedding 模型：

```env
# OpenAI
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small

# 国内代理（可选）
OPENAI_BASE_URL=https://api.openai.com/v1  # 需配置代理
```

### 文档分块配置

```env
CHUNK_SIZE=500      # 每段字符数
CHUNK_OVERLAP=50    # 段落重叠字符数
```

### 向量检索配置

在对话时可通过参数调整：

- `top_k`: 检索段落数量（默认 5）
- `min_score`: 最低相似度分数（默认 0.5）

---

## 常见问题

### 1. 向量数据库连接失败

```bash
# 检查 Qdrant 是否启动
curl http://localhost:6333/health

# 重启 Qdrant
docker restart mini_kb_qdrant
```

### 2. 数据库连接失败

```bash
# 检查 MySQL 是否启动
docker logs mini_kb_mysql

# 重启 MySQL
docker restart mini_kb_mysql
```

### 3. LLM 调用失败

- 检查 `OPENAI_API_KEY` 是否正确
- 检查网络能否访问 OpenAI API
- 查看后端日志错误信息

### 4. 文档解析失败

- 确保文档编码为 UTF-8
- txt/md 文件大小建议 < 10MB

---

## 开发指南

### 后端代码规范

```bash
# 代码格式化
ruff check .

# 运行测试（待实现）
pytest
```

### 前端代码规范

```bash
# 开发
npm run dev

# 构建
npm run build

# 预览构建结果
npm run preview
```

---

## 扩展功能

如需扩展以下功能，可参考 MaxKB 源码：

- [ ] 工作流引擎
- [ ] MCP 工具调用
- [ ] 多模型支持
- [ ] PDF 解析
- [ ] Web 爬取
- [ ] 问题生成
- [ ] 日志审计

---

## License

MIT License
