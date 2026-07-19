# 检智台：IVD 企业私有知识助手

面向 IVD 与第三方医学检验企业的可部署 RAG 应用。系统把项目手册、标本采集 SOP、质量文件、报告说明等内部资料转成可检索知识库，并在回答中返回文件、页码和原文片段，帮助营销、客服、医学、实验室和质量部门使用同一套可追溯知识。

> 医疗安全边界：本项目用于企业内部知识检索和业务辅助，不生成或替代临床诊断。

## 核心能力

- **企业私有知识库**：上传 PDF、TXT、Markdown；文件和 Chroma 索引保存在部署环境，不提交到 Git。
- **混合检索**：中文 BM25 关键词检索与多语种向量语义检索，通过倒数排名融合提升召回稳定性。
- **可追溯回答**：回答基于检索资料生成，并展示来源文件、PDF 页码和原文片段。
- **IVD 工作流**：内置综合问答、营销项目咨询、检验前质量、报告辅助解读、异常与客诉闭环五种场景。
- **全栈交付**：FastAPI、原生 Web 工作台、OpenAPI 文档、健康检查、Bearer Token、Docker 持久化部署。
- **数字化系统对接**：企业微信机器人、OA 或流程自动化平台可通过标准 REST 接口调用；仓库不虚构任何第三方平台凭证或生产连接。

## 技术架构

```text
浏览器 / 企业微信 / OA
          |
      FastAPI REST
          |
   KnowledgeBase 模块
     /           \
BM25 关键词检索   Chroma 向量检索
     \           /
      排名融合 + 引用
          |
 OpenAI 兼容的大语言模型
```

- 后端：Python 3.12、FastAPI、Uvicorn
- RAG：LangChain、ChromaDB、Rank-BM25
- Embedding：`paraphrase-multilingual-MiniLM-L12-v2`，可通过环境变量替换
- LLM：任何 OpenAI 兼容接口，默认配置示例为 DeepSeek
- 前端：原生 HTML、CSS、JavaScript，无前端构建步骤

## 本地运行

### 1. 准备环境

需要 Python 3.12。建议使用虚拟环境：

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

macOS / Linux：

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

编辑 `.env`，至少设置：

```dotenv
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

### 2. 启动

```bash
python server.py
```

Windows 也可以双击 `start.bat`。打开 [http://localhost:8502](http://localhost:8502)，接口文档位于 [http://localhost:8502/docs](http://localhost:8502/docs)。

首次导入文档时会下载约 470 MB 的多语种 embedding 模型，后续从本机缓存加载。默认使用 Hugging Face 官方端点；仅在确认镜像兼容当前 Hub 客户端后再修改 `HF_ENDPOINT`。

从旧版项目升级时，请先备份 `data` 中的原始文件，再在工作台清空旧索引并重新上传资料。旧版 `all-MiniLM-L6-v2` 索引不能与当前多语种 embedding 索引混用。

## Docker 部署

1. 复制 `.env.example` 为 `.env` 并配置 LLM。
2. 建议设置高强度 `APP_ACCESS_TOKEN`，公网部署时还应在反向代理层启用 HTTPS。
3. 构建并启动：

```bash
docker compose up -d --build
docker compose ps
```

打开 `http://服务器地址:8502`。Compose 使用命名卷分别保存上传资料、Chroma 索引和模型缓存，容器重建不会丢失知识库。

停止服务：

```bash
docker compose down
```

不要使用 `docker compose down -v`，除非确实要删除全部知识库数据和模型缓存。

### 单容器平台

Render、Railway、云托管容器等平台可直接使用仓库中的 `Dockerfile`：

- 健康检查路径：`/health`
- 容器端口：读取平台提供的 `PORT`，默认 `8502`
- 必填 Secret：`LLM_API_KEY`
- 建议 Secret：`APP_ACCESS_TOKEN`
- 持久化目录：`/app/data`、`/app/chroma_db`、`/home/appuser/.cache/huggingface`

没有持久化磁盘的平台会在重新部署后丢失用户上传资料，不适合生产知识库。

## 配置

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `LLM_API_KEY` | 空 | OpenAI 兼容模型密钥，问答必填 |
| `LLM_BASE_URL` | DeepSeek API | 模型接口地址 |
| `LLM_MODEL` | `deepseek-chat` | 模型名称 |
| `EMBEDDING_MODEL` | 多语种 MiniLM | Hugging Face embedding 模型 |
| `HF_ENDPOINT` | `huggingface.co` | Hugging Face 模型端点 |
| `HF_OFFLINE` | `false` | 模型已缓存时可设为 `true` |
| `APP_ACCESS_TOKEN` | 空 | 设置后所有 `/api/*` 请求需要 Bearer Token |
| `PORT` | `8502` | HTTP 监听端口 |
| `MAX_UPLOAD_MB` | `15` | 单文件大小上限 |
| `DATA_DIR` | 项目下 `data` | 上传文件目录 |
| `CHROMA_DIR` | 项目下 `chroma_db` | 向量索引目录 |
| `MODEL_CACHE_DIR` | 项目下 `.model_cache` | embedding 模型缓存目录 |

## 使用流程

1. 如果部署设置了 `APP_ACCESS_TOKEN`，在工作台左下角录入访问凭证。
2. 上传企业已批准使用的项目手册、SOP、质量文件或报告说明。
3. 选择与问题匹配的业务场景。
4. 提问并核对回答下方的引用依据。
5. 资料未覆盖时，系统应明确说明，不应把模型常识当成企业规范。

## 企业微信、OA 与自动化对接

系统提供标准 REST 接口，第三方系统只需在自己的机器人回调或流程节点中调用，无需修改检索实现。

```bash
curl -X POST http://localhost:8502/api/chat \
  -H "Authorization: Bearer YOUR_APP_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"EDTA 全血的运输要求是什么？","scenario":"pre_analytics_quality"}'
```

典型集成流程：企业微信机器人接收员工问题，OA/机器人后端完成身份校验，再调用 `/api/chat`，最后把 `answer` 和 `sources` 转回消息卡片。`APP_ACCESS_TOKEN` 只用于系统间访问控制，不等同于完整的员工权限体系；生产环境应由网关或 OA 传递已验证的用户身份并记录审计日志。

主要接口：

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `GET` | `/health` | 容器健康检查，无需鉴权 |
| `GET` | `/api/scenarios` | 获取 IVD 业务场景 |
| `GET` | `/api/status` | 获取文档和知识片段数量 |
| `POST` | `/api/upload` | 上传并建立索引 |
| `POST` | `/api/chat` | 混合检索并生成有引用的回答 |
| `POST` | `/api/clear` | 删除上传资料和索引 |

## 测试

测试使用 Python 标准库，无需额外测试依赖：

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
```

当前测试覆盖健康检查、可选 Bearer Token、问题校验、IVD 场景接口、场景透传和混合检索融合排序。真实 LLM 调用需要有效密钥和网络，因此不纳入离线自动化测试。

## 项目结构

```text
server.py             FastAPI 应用工厂与 HTTP 接口
knowledge_base.py     文档入库、混合检索、回答与引用
rag_pipeline.py       文档解析、切分与中文分词
ivd_scenarios.py      IVD 业务场景定义
config.py             环境配置
CONTEXT.md            IVD 领域统一语言
static/               企业知识工作台
tests/                公共接口与检索行为测试
Dockerfile            单容器部署
compose.yaml          带持久化卷的部署示例
```

## 安全与生产限制

- `.env`、上传文件和 Chroma 索引已加入 `.gitignore`，不要将真实密钥或患者数据提交到 GitHub。
- 上传文件名、模型回答和引用内容均通过文本节点渲染，避免作为 HTML 执行。
- 公网部署必须使用 HTTPS，并建议在网关增加员工身份、部门权限、限流和审计。
- 当前版本是单实例文件存储。需要多副本或高并发时，应将文件和索引迁移到共享对象存储及独立向量数据库。
- 上传真实医学资料前，应完成脱敏、数据授权和企业合规评审。

## License

本项目暂未声明开源许可证。上传 GitHub 可用于代码展示；如需允许他人复制、修改或分发，请由仓库所有者选择并添加合适的许可证。
