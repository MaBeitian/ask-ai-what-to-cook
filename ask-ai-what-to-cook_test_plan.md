# ask-ai-what-to-cook 项目测试计划（Test Plan）

**文档版本**：`v0.1`
**配套代码版本**：`v0.1`
**最后更新**：`2026-07-01`

---

## 0. 文档元信息

| 字段 | 值 | 说明 |
|------|-----|------|
| 项目名称 | `ask-ai-what-to-cook` | snake_case |
| 配套代码仓库 | `本地文件`（未使用 git） | 用户桌面项目 |
| 维护人 | `马北田` | 项目负责人 |
| 当前启用的测试层 | `IT（手动）` | 见 §1 |
| 最近一次完整跑测日期 | `2026-07-01` | 首次跑通 |

---

## 1. 测试方法与流程

> 测试层定义与适用范围详见 agent-large-coding-project-develop-guidance skill 的 `prj_test_guide.md` 的 §2。

### 1.1 启用的测试层

#### UT 单元测试

不适用（本项目为 CLI 工具，业务逻辑集中在两个 Python 文件，主要靠 IT 端到端验证。代码量小到不值得引入 pytest 单测框架）。

#### IT-F 隔离伪脚本集成测试

不适用（用真实 Chroma + bge-m3 即可，无需 fake）。

#### IT 真实环境集成测试

**目的**：验证 CLI 端到端：扫描 → embedding → 入库 → 查询全链路正确。

**跑测方式**：手动跑 CLI 命令验证（项目小，未引入 pytest）。

**外部依赖**：
- `bge-m3` 模型（本地，2.3GB，路径 `Scripts/bge-m3/`）
- `Chroma DB`（本地持久化到 `Scripts/chroma_db/`）

**成本与频次限制**：
- 首次 sync：约 20 分钟（CPU 编码 916 道菜）
- 增量 sync：几秒
- query：1-2 秒（含模型加载）

#### PT 性能压力测试

不适用（CLI 工具，无需性能压测）。

### 1.2 测试流程

1. **环境验证**：确认 `Scripts/bge-m3/` junction 有效；`pip install -r Scripts/requirements.txt` 已装
2. **冷启动 sync**：`python Scripts/recipe_rag.py sync` → 等待 ~20 分钟 → 检查 `Scripts/state.json` 和 `Scripts/chroma_db/` 已生成
3. **query 验证**：`python Scripts/recipe_rag.py query "测试查询"` → 检查返回 JSON 含 `file_path`、`score`、`text_preview`
4. **增量 sync**：往 `Dishes/` 新增一个 .md 文件 → 再跑 sync → 检查 state.json 新增记录、DB 数量 +1
5. **变更检测**：修改一个 .md 文件内容（不改文件名）→ 再跑 sync → 检查对应记录被重新 embedding
6. **删除检测**：删一个 .md 文件 → 再跑 sync → 检查 state.json 和 DB 都同步删除
7. **rebuild 验证**：`python Scripts/recipe_rag.py rebuild --confirm` → 检查 Chroma DB 和 state.json 被清空后重建
8. **--help 验证**：`python Scripts/recipe_rag.py --help` → 检查输出含所有子命令说明

### 1.3 测试用例覆盖度

| 场景 | UT | IT-F | IT | 备注 |
|------|----|----|----|------|
| 冷启动 sync（首次全量入库）| — | — | ✅ | 已验证（2026-07-01，916 道菜入库）|
| 增量 sync（新文件）| — | — | ⏳ TODO | 需手动添加文件测试 |
| 增量 sync（修改文件 mtime/size 变）| — | — | ⏳ TODO | 需修改文件测试 |
| 增量 sync（删除文件）| — | — | ⏳ TODO | 需删除文件测试 |
| query 返回相关菜谱 | — | — | ✅ | 已验证（"怎么做麻婆豆腐" → Top-1 = 麻婆豆腐.md，score 0.79）|
| query 排序正确性 | — | — | ✅ | 分数从高到低（0.79, 0.66, 0.64）|
| status 显示 DB 状态 | — | — | ⏳ TODO | 需跑一遍 |
| rebuild 清空 + 重建 | — | — | ⏳ TODO | 边界场景 |
| --help 显示所有子命令 | — | — | ⏳ TODO | 简单检查 |
| 错误处理（不存在路径 / 空目录）| — | — | ⏳ TODO | 边界场景 |

---

## 2. 测试目录结构

### 2.1 与默认布局的关系

无 `test_scripts/` 目录（项目体量小，未引入 pytest 自动化测试框架）。

### 2.2 本项目测试子目录启用清单

| 子目录 | 启用 |
|--------|------|
| `test_scripts/ut_*/` | 否 |
| `test_scripts/it_f_*/` | 否 |
| `test_scripts/it_*/` | 否（手动跑 CLI 验证）|
| `test_scripts/pt_*/` | 否 |
| `test_data/` | 否（用真实 Dishes 数据）|
| `test_notes/` | 否 |
| `test_reports/` | 否 |
| `test_tools/` | 否 |

### 2.3 与默认布局的差异

本项目无自动化测试目录。**所有测试通过手动跑 CLI 命令验证**（详见 §1.2 测试流程）。测试结果直接观察 stdout 输出。

| 差异点 | 本项目做法 | 原因 |
|--------|----------|------|
| 无 `test_scripts/` | 用手动 CLI 验证 | 项目小（2 个 Python 文件），不值得引入 pytest |
| 无 `test_data/` | 用真实 `Dishes/` 数据 | 菜谱数据本身就是真实数据 |
| 无 `test_reports/` | 观察 stdout | 无结构化报告需求 |

---

## 3. 测试工具

| 工具 | 版本 | 用途 | 备注 |
|------|------|------|------|
| 手动 CLI | — | 测试入口 | `python Scripts/recipe_rag.py {sync\|query\|status\|rebuild\|--help}` |
| PowerShell `Get-ChildItem` | — | 验证 Dishes 状态 | 计数 / 抽查文件 |
| PowerShell `Get-Content` | — | 抽查 state.json | 验证状态正确 |

**安装方式**：N/A（无测试框架）。

---

## 4. 测试环境

### 4.1 软件环境

| 软件 | 版本 | 必备性 | 备注 |
|------|------|--------|------|
| Python | 3.10+ | 必备 | 同主项目 |
| bge-m3 模型 | 已下载到 `Scripts/bge-m3/` | 必备 | 2.3GB，junction 引用 |
| chromadb | 1.5.x | 必备 | 见 requirements.txt |
| sentence-transformers | 5.x | 必备 | 见 requirements.txt |

### 4.2 硬件 / 操作系统

- 推荐 OS：Windows 10/11（开发机）、macOS、Linux
- CPU 即可（无需 GPU；bge-m3 CPU 编码 916 道菜 ~20 分钟）
- 推荐内存：8GB+（bge-m3 加载约 2.3GB）

### 4.3 网络与外部依赖

- 联网：**不必要**（bge-m3 本地化，Chroma 本地化）
- 外部 API：无

### 4.4 环境变量 / 配置

不适用（CLI 无运行时配置）。

### 4.5 环境隔离与复用

不适用（无外部依赖、无 CI）。

---

## 5. 临时文件与清理规则

**与默认一致**：临时文件（如未来引入 IT 自动化测试时）放 `workspace/tmp/`（按 OpenClaw 规范）。本项目当前无需 IT 临时文件。

---

## 6. 收尾检查清单

| 检查项 | 对应规范条目 | 状态 | 备注 |
|--------|-------------|------|------|
| 临时测试资源已清理 ✓ | test_guide §五 + dev_guide §6.3 | 是 | 无临时文件产生 |
| 测试目录与本文档同步 ✓ | test_guide §五 + dev_guide §6.2 | 是 | 无 `test_scripts/` 目录 |
| 坑点记录进 test_notes ✓（如有）| test_guide §五 + dev_guide §6.4 | 不需要 | 项目小，文档同步即可 |
| test_reports 已归档 ✓（如有）| test_guide §五 + dev_guide §6.4 | 不需要 | 手动跑无报告 |

---

## 7. 变更记录

| 日期 | 变更内容 | 对应 commit | 变更人 |
|------|---------|------------|--------|
| 2026-07-01 | 初版 | 无（未用 git）| 马北田 |

---

## 附录：手动测试命令速查

```bash
# 冷启动 sync（首次或 rebuild 后）
python Scripts/recipe_rag.py sync

# 增量 sync（修改 Dishes 后）
python Scripts/recipe_rag.py sync

# 查询
python Scripts/recipe_rag.py query "怎么做麻婆豆腐" --top-k 5
python Scripts/recipe_rag.py query "川菜" --top-k 3
python Scripts/recipe_rag.py query "早餐" --top-k 3

# 状态
python Scripts/recipe_rag.py status

# 重建
python Scripts/recipe_rag.py rebuild --confirm

# 帮助
python Scripts/recipe_rag.py --help
python Scripts/recipe_rag.py sync --help
```