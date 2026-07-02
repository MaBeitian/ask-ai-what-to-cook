---
name: ask-ai-what-to-cook
description: 当用户想查菜谱、问"今天吃什么"、"怎么做 X 菜"、"推荐川菜/素菜"、"找含 X 食材的菜"等烹饪相关问题时调用。本工具是一个本地菜谱 RAG 知识库（基于 bge-m3 + Chroma），提供 CLI JSON 输出，可被任意 AI agent 集成。
metadata:
  {
    "openclaw":
      {
        "emoji": "🍳"
      }
  }
---

# ask-ai-what-to-cook（AI 今天做啥饭？）

> 本地菜谱 RAG 知识库 —— 菜谱库 + bge-m3 Embedding + Chroma 向量检索

## 简介

本项目是一个**菜谱 RAG 工具**，专为 AI agent 设计：

- 📚 **菜谱库**：`../Dishes/` 目录下所有 `.md` 文件（用户自由组织）
- 🔍 **Embedding**：`bge-m3`（中文 SOTA，本地推理）
- 🗄️ **向量库**：`Chroma`（持久化到 `chroma_db/`）
- 💻 **CLI**：`recipe_rag.py`，JSON 输出，方便 agent 集成

**核心原则**：**只检索、不生成**。LLM 推理留给上层 agent 负责。

## 何时调用我

✅ **应该调用**：

| 用户场景 | 示例查询 |
|---------|---------|
| 用户问"今天吃什么" | `query "今天吃什么"` |
| 用户想做法但不知道步骤 | `query "怎么做麻婆豆腐"` |
| 用户按菜系搜索 | `query "川菜 家常"` |
| 用户按食材搜索 | `query "用五花肉"` |
| 用户按场景搜索 | `query "下饭 简单"` |
| 用户按辣度搜索 | `query "微辣 家常菜"` |

❌ **不应该调用**：

- 用户问与做菜无关的问题（闲聊、技术问题、新闻等）
- 用户已经知道具体菜名且只想要该菜的全文（直接读 `Dishes/` 下的 `.md` 文件即可，不必经过 RAG）

## 快速调用

### 1. 查询菜谱（主命令）

```bash
uv run Scripts/recipe_rag.py query "怎么做红烧肉" --top-k 5
```

输出 JSON（stdout）：

```json
{
  "query": "怎么做红烧肉",
  "top_k": 5,
  "results": [
    {
      "file_path": "HowToCook/dishes/meat_dish/红烧肉/南派红烧肉.md",
      "score": 0.83,
      "distance": 0.17,
      "text_preview": "# 南派红烧肉的做法\n\n...",
      "metadata": {
        "file_path": "HowToCook/dishes/meat_dish/红烧肉/南派红烧肉.md",
        "mtime": 1782667690.0,
        "size": 1234
      }
    }
  ]
}
```

### 2. 同步菜谱库到 RAG（手动触发）

```bash
uv run Scripts/recipe_rag.py sync
```

**触发时机**：

- 第一次部署（首次入库）
- 用户往 `Dishes/` 加了/删了/改了菜谱文件
- 切换 embedding 模型后

**检测策略**：mtime + size（不是 hash，速度快）

### 3. 查看状态

```bash
uv run Scripts/recipe_rag.py status
```

显示 DB 文件数 / Dishes 文件数 / 孤儿文件等。

### 4. 清空重建

```bash
uv run Scripts/recipe_rag.py rebuild --confirm
```

**警告**：会清空 `chroma_db/` 和 `state.json`，下次 `sync` 会重新 embedding 全部菜谱（CPU 上约 20 分钟）。

## CLI 帮助

```bash
uv run Scripts/recipe_rag.py --help
uv run Scripts/recipe_rag.py sync --help
uv run Scripts/recipe_rag.py query --help
```

## 输入参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `query` (位置参数) | 必填 | 自然语言查询文本 |
| `--top-k` | 5 | 返回前 K 个结果 |
| `--db-dir` | `Scripts/chroma_db` | Chroma 持久化目录 |
| `--model-dir` | `Scripts/bge-m3` | Embedding 模型目录 |

## 输出字段说明

| 字段 | 类型 | 含义 |
|------|------|------|
| `file_path` | str | 相对 `Dishes/` 的路径，例：`HowToCook/dishes/meat_dish/红烧肉.md` |
| `score` | float | 相似度 0-1，越高越相关（1 - cosine distance）|
| `distance` | float | 余弦距离，0 = 完全相同 |
| `text_preview` | str | 菜谱前 300 字符预览（足以判断是不是用户要的）|
| `metadata.file_path` | str | 同 `file_path` |
| `metadata.size` | int | 文件大小（字节）|
| `metadata.mtime` | float | 修改时间（unix timestamp）|

## Agent 使用建议

### 推荐工作流

```python
# 1. 调用 RAG 检索
import subprocess, json

result = subprocess.run(
    ["uv", "run", "Scripts/recipe_rag.py", "query", "今天吃什么", "--top-k", "5"],
    capture_output=True, text=True
)
data = json.loads(result.stdout)

# 2. 拿到 top 候选的 file_path
for r in data["results"]:
    abs_path = f"Dishes/{r['file_path']}"
    # 读完整菜谱（text_preview 只有 300 字）
    full_text = open(abs_path, encoding="utf-8").read()
    # ... 用 LLM 合成答案
```

### 注意事项

1. **不要直接用 `text_preview` 合成答案** —— 只有 300 字符，步骤可能不完整。读全文。
2. **`file_path` 是相对路径** —— 实际读文件需要 `Dishes/{file_path}` 拼接。
3. **返回结果是 RAG 检索的近似** —— 不是精确匹配，可能有语义偏差。可以让 LLM 二次过滤。
4. **如果 query 太模糊**（如"做好吃的"），返回结果可能不精准。提示用户具体化。

## 安装 / 部署

详见 [../README.md](../README.md)。

**关键依赖**：

- `chromadb>=1.0`
- `sentence-transformers>=4.0`
- `bge-m3` 模型（2.14GB，gitignore 排除，需单独下到 `Scripts/bge-m3/`）

**下载方法（首次部署）**：

```bash
# 方式 A：ModelScope 魔搭社区（国内推荐）
uv pip install -U modelscope
uv run python -c "from modelscope import snapshot_download; snapshot_download('Xorbits/bge-m3', local_dir='Scripts/bge-m3')"

# 方式 B：HuggingFace
uv pip install -U huggingface_hub
uv run huggingface-cli download BAAI/bge-m3 --local-dir Scripts/bge-m3
```

## 常见错误

| 错误 | 原因 | 修法 |
|------|------|------|
| `ModuleNotFoundError: ingest` | 脚本不在 Scripts/ 下 | 必须从项目根目录运行 |
| `model.safetensors not found` | `Scripts/bge-m3/` 缺失或损坏 | 重新下载 bge-m3（见上方「下载方法」） |
| 查询返回空数组 | Dishes 下没文件 / 还没 sync | 跑 `uv run Scripts/recipe_rag.py sync` |
| Chroma 损坏 | 异常中断导致 | `uv run Scripts/recipe_rag.py rebuild --confirm` |

## 项目文件结构

```
ask-ai-what-to-cook/
├── Dishes/                  ← 菜谱库（递归扫描所有 .md）
├── Scripts/                 ← 本目录（CLI + 同步逻辑）
│   ├── recipe_rag.py        ← CLI 主入口
│   ├── ingest.py            ← 同步 + 查询逻辑
│   ├── SKILL.md             ← 本文件
│   ├── bge-m3/              ← Embedding 模型（gitignored）
│   ├── chroma_db/           ← 向量库（gitignored）
│   └── state.json           ← 同步状态（gitignored）
├── pyproject.toml           ← uv 依赖声明
├── uv.lock                  ← 锁定依赖版本（可复现）
├── .venv/                   ← 虚拟环境（gitignored）
├── ask-ai-what-to-cook_prj_structure.md  ← 设计文档
├── ask-ai-what-to-cook_test_plan.md      ← 测试计划
└── README.md
```

## 关联文档

- [README.md](../README.md) — 快速开始
- [ask-ai-what-to-cook_prj_structure.md](../ask-ai-what-to-cook_prj_structure.md) — 设计文档
- [ask-ai-what-to-cook_test_plan.md](../ask-ai-what-to-cook_test_plan.md) — 测试计划