# ask-ai-what-to-cook 代码结构说明文档（Code Structure Description）

**文档定位**：描述 ask-ai-what-to-cook 项目当前的代码结构——技术栈、文件组织、资源边界。

**配套文档**：
- 测试计划：本目录 `ask-ai-what-to-cook_test_plan.md`
- 模板标记规范：agent-markdown-templates-guidance skill

---

## 0. 文档元信息

| 字段 | 值 |
|------|-----|
| 项目名 | `ask-ai-what-to-cook` |
| 文档版本 | `v0.1` |
| 维护人 | `马北田` |
| 最后更新 | `2026-07-02` |
| 配套代码版本 | `v0.1` |
| 配套设计文档版本 | `v0.1` |

---

## 1. 技术栈声明

### 1.1 编程语言与版本

| 项 | 值 | 说明 |
|----|----|------|
| 主语言 | `Python` | CLI 工具 |
| 语言版本 | `3.10+` | 3.10 已测 |
| 解释器 | `CPython` | — |
| 辅助语言 | `无` | — |

### 1.2 开发平台

| 项 | 值 | 说明 |
|----|----|------|
| 主要开发 OS | `Windows 10/11` | 开发机 |
| 目标硬件架构 | `x86_64` | — |
| IDE | `VS Code` | — |
| 必备工具链 | `git、uv、Python 3.10+` | — |

### 1.3 部署平台

| 项 | 值 | 说明 |
|----|----|------|
| 部署形态 | `单体`（CLI 工具） | 本地运行 |
| 目标 OS | `Windows / macOS / Linux` | 跨平台 Python |
| 部署节点清单 | `无（本地单进程）` | — |
| 容器化 | `无` | — |
| 网络与端口 | `无网络服务` | 不开端口 |

### 1.4 框架、包、库、轮子

**核心框架**
- `chromadb 1.5.x` — 向量数据库（本地持久化）

**领域相关包**
- `sentence-transformers 5.x` — Embedding 模型加载与推理
- `bge-m3` — 中文 Embedding 模型（HuggingFace/ModelScope 下载，2.3GB）

**基础设施相关包**
- 标准库：`argparse`、`json`、`pathlib`、`datetime`、`hashlib`

**自研 / 第三方"轮子"**
- `recipe_rag.py` — 自研 CLI 入口（Thin Entry + 派发到 `ingest.py`）
- `ingest.py` — 自研同步 + 查询逻辑

**依赖版本固定策略**
- `pyproject.toml` 声明依赖范围（`chromadb>=1.0`、`sentence-transformers>=4.0`）
- `uv.lock` 锁定所有传递依赖的精确版本 + hash，确保可复现
- 依赖隔离在 `.venv/` 虚拟环境，不污染全局 Python

### 1.5 配置与环境变量清单

不适用（本项目无运行时配置，所有路径用 CLI 参数或默认值）。

### 1.6 CI / CD 配置

不适用（本项目当前无 CI/CD，所有构建与部署均为手动操作）。

---

## 2. 代码文件结构

### 2.1 部署节点总览

不适用（单体 CLI 项目）。

### 2.2 全体文件结构图

```
ask-ai-what-to-cook/                                          # 项目根目录
├── Dishes/                                       # 菜谱源（用户自由组织，递归扫描所有 .md）
│   ├── HowToCook/                                # 来自 Anduin2017/HowToCook
│   │   ├── README.md                             # (跳过，README 不是菜谱)
│   │   ├── CODE_OF_CONDUCT.md                    # (跳过)
│   │   ├── tips/                                 # 厨房知识
│   │   └── dishes/
│   │       ├── aquatic/
│   │       ├── breakfast/
│   │       ├── condiment/
│   │       ├── dessert/
│   │       ├── drink/
│   │       ├── meat_dish/
│   │       ├── semi-finished/
│   │       ├── soup/
│   │       ├── staple/
│   │       ├── template/                         # (跳过，含"菜谱模板.md")
│   │       └── vegetable_dish/
│   └── OtherDishes/                              # 来自网络
│       └── *.md
├── Scripts/                                      # RAG 工具主目录
│   ├── recipe_rag.py                             # ✅ CLI 入口（sync/query/status/rebuild + --help）
│   ├── ingest.py                                 # ✅ 同步 + 查询逻辑（chromadb + sentence-transformers）
│   ├── bge-m3/                                   # ✅ Embedding 模型目录（gitignored，2.14GB）
│   ├── state.json                                # ✅ 同步状态（每文件 mtime+size）
│   └── chroma_db/                                # ✅ Chroma 持久化（自动生成）
├── pyproject.toml                                # ✅ uv 依赖声明
├── uv.lock                                       # ✅ uv 锁定文件（可复现）
├── .venv/                                        # ✅ 虚拟环境（gitignored）
├── 菜谱模板.md                                    # 菜谱模板（来自 agent-markdown-templates-guidance skill）
├── ask-ai-what-to-cook_prj_structure.md                       # ✅ 本文档
├── ask-ai-what-to-cook_test_plan.md                           # ✅ 测试计划
├── README.md                                     # 项目入口说明（用户维护）
└── tmp/                                          # 临时文件（OpenClaw 规范）— 在 workspace 而非 ask-ai-what-to-cook 下
```

### 2.3 文件 / 目录功能说明

| 路径 | 类型 | 功能 | 创建者 | 使用者 |
|------|------|------|--------|--------|
| `Dishes/` | 目录 | 用户菜谱库，递归扫描所有 .md 文件 | 用户 | `ingest.scan_dishes()` |
| `Scripts/recipe_rag.py` | 文件 | CLI 入口，参数解析 + 派发 | agent | 人 / agent |
| `Scripts/ingest.py` | 文件 | 同步逻辑（mtime+size 检测）和查询逻辑 | agent | `recipe_rag.py` |
| `Scripts/bge-m3/` | Junction | Embedding 模型路径（junctions 指向 modelscope 缓存，节省 2.3GB） | agent | `SentenceTransformer` |
| `Scripts/state.json` | 文件 | 同步状态记录（每文件 mtime+size+indexed_at） | `do_sync()` | `do_sync()` 增量检测 |
| `Scripts/chroma_db/` | 目录 | Chroma 持久化（向量 + 元数据） | Chroma 客户端 | `get_chroma_collection()` |
| `pyproject.toml` | 文件 | uv 依赖声明 | agent | `uv sync` |
| `uv.lock` | 文件 | uv 锁定文件（精确版本 + hash） | `uv sync` | 确保可复现 |
| `菜谱模板.md` | 文件 | 菜谱模板（带 `{{}}` / `!!` 标记） | agent | 用户新建菜谱时参考 |

### 2.4 结构化视图

#### 2.4.1 模块依赖图

```
recipe_rag.py ──import──> ingest.py ──import──> chromadb
                                              ──import──> sentence_transformers
                                                              │
                                                              ▼
                                                       bge-m3 模型（本地）
```

**文字版**：
- `recipe_rag.py` → `ingest.py` （模块调用）
- `ingest.py` → `chromadb` （向量数据库客户端）
- `ingest.py` → `sentence-transformers` （Embedding 推理）

#### 2.4.2 数据流图

```
                        ┌─────────────────────────────┐
[输入] Dishes/*.md ──> │ ingest.scan_dishes            │
                        │ ingest.do_sync               │
                        │   ↓                         │
                        │ SentenceTransformer (bge-m3) │
                        │   ↓                         │
                        │ embeddings (1024-dim)        │
                        │   ↓                         │
                        │ Chroma collection.add        │
                        └─────────────────────────────┘
                                       ↓
                        ┌─────────────────────────────┐
[查询] "怎么做麻婆豆腐" ──>│ ingest.do_query             │
                        │   ↓                         │
                        │ model.encode(query)          │
                        │   ↓                         │
                        │ Chroma collection.query      │
                        │   ↓                         │
                        │ top-k results (JSON stdout)  │
                        └─────────────────────────────┘
```

### 2.5 入口与启动流程

**启动命令**：

```bash
# 同步（手动触发）
uv run Scripts/recipe_rag.py sync

# 查询
uv run Scripts/recipe_rag.py query "怎么做麻婆豆腐" --top-k 5

# 状态
uv run Scripts/recipe_rag.py status

# 重建
uv run Scripts/recipe_rag.py rebuild --confirm

# 帮助
uv run Scripts/recipe_rag.py --help
```

**故障停机策略**：不适用（CLI 工具，无常驻进程）。

### 2.6 安全敏感点

不适用（本项目无密钥、无外部 API、无网络服务）。

---

## 3. 资源清单

### 3.1 节点级资源清单

不适用（单体项目）。

### 3.2 系统整体资源清单

#### 3.2.1 输入资源

| 资源名 | 来源 | 形态 | 接入方式 | 备注 |
|--------|------|------|---------|------|
| 菜谱文件 | `Dishes/**.md` | Markdown | 文件系统递归扫描 | 用户自由组织 |

#### 3.2.2 可调用与可影响外部资源

| 资源名 | 类型 | 形态 | 接入方式 | 影响范围 | 备注 |
|--------|------|------|---------|---------|------|
| 文件系统 | 本地 | 路径 | `pathlib` | 读 / 写 | 整个项目目录 |
| bge-m3 模型 | 本地 | safetensors | `SentenceTransformer` | 推理 | 2.3GB |
| （无外部 API）| — | — | — | — | — |

#### 3.2.3 输出资源

| 资源名 | 形态 | 存储位置 | 生命周期 | 备注 |
|--------|------|---------|---------|------|
| state.json | JSON | `Scripts/state.json` | 持续到 `rebuild` | 同步状态 |
| Chroma DB | 二进制 | `Scripts/chroma_db/` | 持续到 `rebuild` | 向量库 |
| 查询结果 | JSON | stdout | 单次调用 | 立即消费 |

---

## 4. 变更与维护

### 4.1 文档同步规则

代码结构变更（新增 / 删除 / 移动文件、新增 / 取消子命令）时，必须同步更新本文档。

### 4.2 变更记录

| 日期 | 变更内容 | 变更人 | 影响章节 |
|------|---------|--------|---------|
| 2026-07-01 | 初版 | 马北田 | 全篇 |
| 2026-07-02 | 改用 uv 管理依赖，删除 requirements.txt | 马北田 | 1.2、1.4、2.2、2.3、2.5、5 |

---

## 5. 后续开发规划

按优先级：

| 优先级 | 任务 | 说明 |
|--------|------|------|
| 🟡 中 | 按 H2 切分 chunk | 粒度更细，"红烧肉食材" 精准召回 |
| 🟢 低 | 营养估算回填 | 用本地食材库算卡路里 |
| 🟢 低 | metadata filter | 支持"川菜"、"30 分钟内"过滤 |
| 🟢 低 | 自动监听 Dishes | 改 mtime 后自动 sync（可选） |

!! 备注：本项目长期目标是作为 RAG 知识库服务于菜谱问答场景。当前 916 道菜已入库，CLI 可用。 !!