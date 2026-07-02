"""Dishes → RAG 同步逻辑

负责：
- 递归扫描 Dishes/ 下所有 .md
- 对比 state.json，识别新增/更新/删除
- 调用 embedding 模型，存入 Chroma
- 维护 state.json
"""

import json
import sys
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List

import chromadb
from sentence_transformers import SentenceTransformer

COLLECTION_NAME = "recipes"


def load_state(state_file: Path) -> Dict:
    """加载 state.json"""
    if state_file.exists():
        return json.loads(state_file.read_text(encoding='utf-8'))
    return {"version": 1, "files": {}}


def save_state(state: Dict, state_file: Path):
    """保存 state.json"""
    state_file.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )


def scan_dishes(dishes_dir: Path) -> Dict[str, Dict]:
    """递归扫描所有 .md 文件
    返回: {rel_path: {size, mtime, abs_path}}
    """
    result = {}
    if not dishes_dir.exists():
        return result
    for md_file in dishes_dir.rglob("*.md"):
        # 跳过模板文件（如 菜谱模板.md）
        if md_file.name.startswith("菜谱模板"):
            continue
        try:
            rel = str(md_file.relative_to(dishes_dir)).replace("\\", "/")
        except ValueError:
            continue
        stat = md_file.stat()
        result[rel] = {
            "size": stat.st_size,
            "mtime": stat.st_mtime,
            "abs_path": str(md_file),
        }
    return result


def get_chroma_collection(db_dir: Path):
    """获取 Chroma collection（不存在则创建）"""
    client = chromadb.PersistentClient(path=str(db_dir))
    collection = client.get_or_create_collection(
        COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )
    return collection


def load_embed_model(model_dir: Path, max_seq_length: int = 512) -> SentenceTransformer:
    """加载 bge-m3 embedding 模型
    max_seq_length 关键：bge-m3 默认 8192，但 CPU 上对每篇 ~1500 字菜谱要 ~12s/篇
    改 512 后约 0.3s/篇，足够覆盖菜谱核心语义（菜名/食材/步骤关键词）
    """
    model = SentenceTransformer(str(model_dir))
    model.max_seq_length = max_seq_length
    return model


def do_sync(
    dishes_dir: Path,
    db_dir: Path,
    state_file: Path,
    model_dir: Path,
    verbose: bool = True,
) -> Dict:
    """执行同步，返回统计"""
    log = lambda *a: print(*a) if verbose else None

    log(f"[sync] Scanning: {dishes_dir}")
    state = load_state(state_file)
    current_files = scan_dishes(dishes_dir)
    state_files = state.get("files", {})

    new_files = []
    updated_files = []
    deleted_files = []
    unchanged_files = []

    # 检测新增 / 更新
    for rel, info in current_files.items():
        if rel not in state_files:
            new_files.append(rel)
        else:
            old = state_files[rel]
            if old["size"] != info["size"] or abs(old["mtime"] - info["mtime"]) > 0.001:
                updated_files.append(rel)
            else:
                unchanged_files.append(rel)

    # 检测删除
    for rel in state_files:
        if rel not in current_files:
            deleted_files.append(rel)

    log(f"[sync] Found: {len(new_files)} new, {len(updated_files)} updated, "
        f"{len(deleted_files)} deleted, {len(unchanged_files)} unchanged")

    # 处理删除（不需 embedding，直接从 DB 移除）
    if deleted_files:
        log(f"[sync] Removing {len(deleted_files)} deleted files from DB...")
        collection = get_chroma_collection(db_dir)
        collection.delete(ids=deleted_files)
        for rel in deleted_files:
            state_files.pop(rel, None)

    # 处理新增 / 更新（需要 embedding）
    to_embed = new_files + updated_files
    if to_embed:
        log(f"[sync] Loading embedding model...")
        model = load_embed_model(model_dir)
        log(f"[sync] Loading Chroma...")
        collection = get_chroma_collection(db_dir)

        # 先删除更新的旧 chunks
        if updated_files:
            log(f"[sync] Removing {len(updated_files)} updated chunks...")
            collection.delete(ids=updated_files)
            for rel in updated_files:
                state_files.pop(rel, None)

        # 批量 embedding + 入库
        log(f"[sync] Embedding {len(to_embed)} files...")
        documents = []
        metadatas = []
        ids = []
        for i, rel in enumerate(to_embed):
            abs_path = Path(current_files[rel]["abs_path"])
            try:
                text = abs_path.read_text(encoding='utf-8').strip()
            except Exception as e:
                log(f"[sync] WARN: Failed to read {rel}: {e}")
                continue
            if not text:
                continue
            documents.append(text)
            metadatas.append({
                "file_path": rel,
                "size": current_files[rel]["size"],
                "mtime": current_files[rel]["mtime"],
            })
            ids.append(rel)
            state_files[rel] = {
                "size": current_files[rel]["size"],
                "mtime": current_files[rel]["mtime"],
                "indexed_at": datetime.now().isoformat(),
            }
            if (i + 1) % 50 == 0:
                log(f"[sync]   read {i+1}/{len(to_embed)}...")

        if documents:
            log(f"[sync] Encoding {len(documents)} documents with bge-m3 (max_seq_length=512)...")
            embeddings = model.encode(
                documents,
                batch_size=16,
                show_progress_bar=True,
                normalize_embeddings=True,
            ).tolist()

            # Chroma 单次 add 上限 ~41666，足够
            log(f"[sync] Adding to Chroma...")
            collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids,
            )

    state["files"] = state_files
    state["last_sync"] = datetime.now().isoformat()
    save_state(state, state_file)

    summary = {
        "new": len(new_files),
        "updated": len(updated_files),
        "deleted": len(deleted_files),
        "unchanged": len(unchanged_files),
        "total_in_db": len(state_files),
    }
    log(f"[sync] DONE: {summary}")
    return summary


def do_query(
    query_text: str,
    db_dir: Path,
    model_dir: Path,
    top_k: int = 5,
) -> List[Dict]:
    """查询"""
    collection = get_chroma_collection(db_dir)
    model = load_embed_model(model_dir)

    q_emb = model.encode([query_text], normalize_embeddings=True).tolist()
    results = collection.query(
        query_embeddings=q_emb,
        n_results=top_k,
    )

    out = []
    if not results or not results.get("ids"):
        return out

    for i, doc_id in enumerate(results["ids"][0]):
        out.append({
            "file_path": doc_id,
            "score": float(1.0 - results["distances"][0][i]) if results.get("distances") else None,
            "distance": float(results["distances"][0][i]) if results.get("distances") else None,
            "text": results["documents"][0][i] if results.get("documents") else "",
            "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
        })
    return out


def do_status(db_dir: Path, dishes_dir: Path, state_file: Path) -> Dict:
    """状态查询"""
    state = load_state(state_file)
    state_files = state.get("files", {})
    current_files = scan_dishes(dishes_dir)

    # DB 中实际文件数
    db_count = 0
    if db_dir.exists():
        try:
            collection = get_chroma_collection(db_dir)
            db_count = collection.count()
        except Exception:
            pass

    # 找出未入库的文件
    not_indexed = [rel for rel in current_files if rel not in state_files]
    # 找出 state 中有但磁盘上没有的（孤儿）
    orphans = [rel for rel in state_files if rel not in current_files]

    return {
        "dishes_dir": str(dishes_dir),
        "dishes_total": len(current_files),
        "db_count": db_count,
        "state_count": len(state_files),
        "last_sync": state.get("last_sync"),
        "not_indexed": not_indexed,
        "orphans_in_state": orphans,
    }


def do_rebuild(dishes_dir: Path, db_dir: Path, state_file: Path, model_dir: Path) -> Dict:
    """清空重建"""
    import shutil
    if db_dir.exists():
        shutil.rmtree(db_dir)
    if state_file.exists():
        state_file.unlink()
    return do_sync(dishes_dir, db_dir, state_file, model_dir)