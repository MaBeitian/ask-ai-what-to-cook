# ask-ai-what-to-cook 🍳
# AI 今天做啥饭？

> 个人菜谱 RAG 知识库 —— 基于 bge-m3 + Chroma 的本地语义检索工具

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache2.0-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-MVP-orange.svg)]()

## 简介

**ask-ai-what-to-cook** 是一个本地运行的菜谱 RAG 工具：

- 📚 内置916道中式家常菜，以统一的.md格式存储，并且可供使用者添加更多菜谱，并且只需要在CLI敲行指令就可以动态更新RAG
- 🔍 用 bge-m3 中文 embedding 做语义检索 ，不会产生额外费用
- 🗄️ 用 Chroma 做本地向量数据库 ，RAG检索菜谱，让你的AGENT返回完全可行的菜谱，不再胡扯
- 💻 提供 CLI 工具，方便人和 agent 调用

适合场景：
- "今天想吃辣的川菜" → 自动找匹配的菜谱
- 本项目内置RAG 帮人查菜谱时，**只检索不生成答案**，LLM 部分留给上层 agent

## 特性

- ✅ **零网络依赖**：bge-m3 模型 + Chroma DB 全部本地
- ✅ **递归扫描**：`Dishes/` 下用户自由组织目录
- ✅ **增量同步**：mtime + size 检测，**只处理变更文件**
- ✅ **手动触发**：`sync` 是显式命令，避免误操作
- ✅ **CLI 友好**：`--help` 列出所有子命令
- ✅ **agent 友好**：JSON 输出，方便解析

## 快速开始

### 1. 装依赖

```bash
uv sync
```

> 本项目使用 [uv](https://docs.astral.sh/uv/) 管理依赖，`uv sync` 会自动创建 `.venv/` 虚拟环境并安装所有依赖。依赖版本锁定在 `uv.lock` 中，确保可复现。

### 2. 准备模型（首次）

模型 `Scripts/bge-m3/` 已被 `.gitignore` 排除（2.14GB），需要单独下载：

**方式 A：ModelScope 魔搭社区（国内推荐）**

```bash
pip install -U modelscope
python -c "from modelscope import snapshot_download; snapshot_download('Xorbits/bge-m3', local_dir='Scripts/bge-m3')"
```

> 说明：`local_dir` 会把模型直接下载到 `Scripts/bge-m3/`（modelscope ≥ 1.9）。
> 如果用旧版 modelscope（1.x 早期）只能用 `cache_dir='Scripts'`，模型会下到
> `Scripts/Xorbits/bge-m3/`，再手动 `mv Scripts/Xorbits/bge-m3 Scripts/bge-m3`。

**方式 B：HuggingFace**

```bash
pip install -U huggingface_hub
huggingface-cli download BAAI/bge-m3 --local-dir Scripts/bge-m3
```

### 3. 准备菜谱

把菜谱 `.md` 文件放到 `Dishes/` 下（子目录、命名随意）：

```
Dishes/
├── HowToCook/
│   └── dishes/
│       ├── breakfast/
│       ├── meat_dish/
│       └── ...
└── OtherDishes/
    └── *.md
```

### 4. 同步到 RAG

```bash
uv run Scripts/recipe_rag.py sync
```

首次会扫描所有 `.md`、embedding、入库。CPU 上 1000 道菜约 20 分钟。

### 5. 查询

```bash
uv run Scripts/recipe_rag.py query "怎么做麻婆豆腐"
uv run Scripts/recipe_rag.py query "川菜" --top-k 5
```

返回 JSON：

```json
{
  "query": "怎么做麻婆豆腐",
  "top_k": 3,
  "results": [
    {
      "file_path": "HowToCook/dishes/meat_dish/麻婆豆腐/麻婆豆腐.md",
      "score": 0.79,
      "text_preview": "# 麻婆豆腐的做法\n\n..."
    }
  ]
}
```

## CLI 子命令

```bash
uv run Scripts/recipe_rag.py sync              # 同步 Dishes → RAG（手动触发）
uv run Scripts/recipe_rag.py query "..."     # 查询
uv run Scripts/recipe_rag.py status           # 查看状态
uv run Scripts/recipe_rag.py rebuild --confirm # 清空重建
uv run Scripts/recipe_rag.py --help           # 帮助
```

## 目录结构

```
ask-ai-what-to-cook/
├── Dishes/                     # 菜谱源（用户自由组织）
├── Scripts/
│   ├── recipe_rag.py           # CLI 入口
│   ├── ingest.py               # 同步 + 查询逻辑
│   ├── pyproject.toml         # uv 依赖声明
│   ├── uv.lock                # 锁定依赖版本（可复现）
│   ├── state.json              # 同步状态（gitignored）
│   ├── chroma_db/              # Chroma 持久化（gitignored）
│   └── bge-m3/                 # Embedding 模型（gitignored, 2.24GB）
├── 菜谱模板.md                  # 菜谱模板（基于 agent-markdown-templates-guidance skill）
├── ask-ai-what-to-cook_prj_structure.md    # 设计文档
├── ask-ai-what-to-cook_test_plan.md        # 测试计划
├── README.md                   # 本文档
├── pyproject.toml             # uv 依赖声明
├── uv.lock                    # 锁定依赖版本（可复现）
├── .venv/                     # 虚拟环境（gitignored）
├── .gitignore
```

## 设计决策

| 决策 | 选择 |
|------|------|
| chunk 策略 | 整文件一切 |
| 变更检测 | mtime + size |
| 同步触发 | 手动 `sync` |
| 向量库 | Chroma（本地持久化）|
| Embedding | bge-m3（中文 SOTA，max_seq_length=512）|
| 依赖管理 | uv（虚拟环境隔离 + uv.lock 锁定）|

详见 [ask-ai-what-to-cook_prj_structure.md](./ask-ai-what-to-cook_prj_structure.md)。

## agent 集成

CLI 输出标准 JSON，可被任何 agent 调用：

```bash
# agent 拿到结果后，再喂给 LLM 合成答案
RESULT=$(uv run Scripts/recipe_rag.py query "今天吃什么")
echo "$RESULT" | jq '.results[0].file_path'  # 拿到菜谱路径
```

## 性能参数

- **bge-m3 max_seq_length**：512（CPU 必需，调小后从 23 小时→20 分钟）
- **batch_size**：16
- **distance metric**：cosine

## TODO

- [ ] 按 H2 切分 chunk（粒度更细）
- [ ] metadata filter（川菜、30 分钟内）
- [ ] 营养估算回填
- [x] 改用 uv 管理依赖（已完成）
- [ ] 增量 sync 全面测试

详见 [ask-ai-what-to-cook_test_plan.md](./ask-ai-what-to-cook_test_plan.md)。

## License

MIT