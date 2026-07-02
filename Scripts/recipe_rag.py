#!/usr/bin/env python3
"""ask-ai-what-to-cook 菜谱 RAG CLI

子命令:
  sync     同步 Dishes 目录到 RAG（手动触发）
  query    查询菜谱
  status   查看 RAG 状态
  rebuild  清空重建

设计：
- chunk 策略：每个 .md 一个 chunk
- 变更检测：mtime + size
- 触发方式：手动 sync
- 目录遍历：递归，Dishes 下用户自由组织
"""

import argparse
import json
import sys
from pathlib import Path

from ingest import do_sync, do_query, do_status, do_rebuild

# 默认路径（脚本在 Scripts/，Dishes 在 Scripts 的兄弟目录）
SCRIPT_DIR = Path(__file__).parent.resolve()
DEFAULT_MODEL_DIR = SCRIPT_DIR / "bge-m3"
DEFAULT_DB_DIR = SCRIPT_DIR / "chroma_db"
DEFAULT_DISHES_DIR = SCRIPT_DIR.parent / "Dishes"
DEFAULT_STATE_FILE = SCRIPT_DIR / "state.json"


def cmd_sync(args):
    summary = do_sync(
        dishes_dir=args.dishes_dir,
        db_dir=args.db_dir,
        state_file=args.state_file,
        model_dir=args.model_dir,
        verbose=True,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_query(args):
    results = do_query(
        query_text=args.query_text,
        db_dir=args.db_dir,
        model_dir=args.model_dir,
        top_k=args.top_k,
    )
    # 输出 JSON，stdout 给 agent 解析
    output = {
        "query": args.query_text,
        "top_k": args.top_k,
        "results": [
            {
                "file_path": r["file_path"],
                "score": r["score"],
                "distance": r["distance"],
                "text_preview": r["text"][:300] + ("..." if len(r["text"]) > 300 else ""),
                "metadata": r["metadata"],
            }
            for r in results
        ],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


def cmd_status(args):
    info = do_status(
        db_dir=args.db_dir,
        dishes_dir=args.dishes_dir,
        state_file=args.state_file,
    )
    print(json.dumps(info, ensure_ascii=False, indent=2))


def cmd_rebuild(args):
    if not args.confirm:
        print(f"[rebuild] Will delete: {args.db_dir} and {args.state_file}")
        print(f"[rebuild] Run with --confirm to proceed.")
        return
    summary = do_rebuild(
        dishes_dir=args.dishes_dir,
        db_dir=args.db_dir,
        state_file=args.state_file,
        model_dir=args.model_dir,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recipe_rag",
        description="ask-ai-what-to-cook 菜谱 RAG 工具（chunk 整文件，mtime+size 变更检测，手动 sync）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
子命令:
  sync     同步 Dishes 目录到 RAG（手动触发）
  query    查询菜谱
  status   查看 RAG 状态
  rebuild  清空重建

示例:
  %(prog)s sync
  %(prog)s query "怎么做红烧肉"
  %(prog)s query "川菜 家常" --top-k 3
  %(prog)s status
  %(prog)s rebuild --confirm
        """,
    )

    subparsers = parser.add_subparsers(dest="command", metavar="<command>", help="可用命令")

    # sync
    p_sync = subparsers.add_parser("sync", help="同步 Dishes 目录到 RAG",
                                    description="递归扫描 Dishes 下所有 .md，与 state.json 对比，"
                                                "识别新增/更新/删除，调用 bge-m3 embedding 入库 Chroma。")
    p_sync.add_argument("--dishes-dir", type=Path, default=DEFAULT_DISHES_DIR,
                         help=f"Dishes 目录（默认: {DEFAULT_DISHES_DIR}）")
    p_sync.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR,
                         help=f"Chroma 数据库目录（默认: {DEFAULT_DB_DIR}）")
    p_sync.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE,
                         help=f"state.json 路径（默认: {DEFAULT_STATE_FILE}）")
    p_sync.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR,
                         help=f"bge-m3 模型目录（默认: {DEFAULT_MODEL_DIR}）")

    # query
    p_query = subparsers.add_parser("query", help="查询菜谱 RAG",
                                    description="输入查询文本，返回 top-k 相关菜谱（含 file_path + text_preview + score）")
    p_query.add_argument("query_text", help="查询文本（如：'怎么做红烧肉'）")
    p_query.add_argument("--top-k", type=int, default=5, help="返回前 K 个结果（默认 5）")
    p_query.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    p_query.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)

    # status
    p_status = subparsers.add_parser("status", help="查看 RAG 状态",
                                      description="显示 DB 文件数、Dishes 总数、未入库文件等")
    p_status.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    p_status.add_argument("--dishes-dir", type=Path, default=DEFAULT_DISHES_DIR)
    p_status.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)

    # rebuild
    p_rebuild = subparsers.add_parser("rebuild", help="清空 RAG 重建",
                                      description="删除 Chroma DB + state.json，重新 sync")
    p_rebuild.add_argument("--dishes-dir", type=Path, default=DEFAULT_DISHES_DIR)
    p_rebuild.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    p_rebuild.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)
    p_rebuild.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    p_rebuild.add_argument("--confirm", action="store_true", help="跳过确认提示")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    dispatch = {
        "sync": cmd_sync,
        "query": cmd_query,
        "status": cmd_status,
        "rebuild": cmd_rebuild,
    }
    try:
        dispatch[args.command](args)
    except KeyboardInterrupt:
        print("\n[abort]", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"[error] {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()