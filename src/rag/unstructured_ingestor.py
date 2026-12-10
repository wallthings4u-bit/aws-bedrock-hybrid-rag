# ==============================================================================
# ファイル名: src/rag/unstructured_ingestor.py
# 概要: Word / PDF から文章チャンクと埋め込み画像を抽出し、ベクトルS3・画像S3へ登録するモジュール
# ==============================================================================

from pathlib import Path
from typing import Any, Dict, Optional

def ingest_unstructured_file(
    path_obj: Path,
    hybrid_engine: Any,
    extractors: Optional[Dict[str, Any]] = None
) -> str:
    # 非構造化データ（Word / PDF）の文章と画像をRAGエンジンへ登録し、結果メッセージを返す
    ext = path_obj.suffix.lower()
    extractors = extractors or {}
    extractor = extractors.get(ext)

    chunks = []
    images = []

    if extractor is not None and hasattr(extractor, "extract"):
        extracted = extractor.extract(str(path_obj))
        chunks = extracted.get("chunks") or extracted.get("texts", [])
        images = extracted.get("images", [])

    if hasattr(hybrid_engine, "add_documents"):
        hybrid_engine.add_documents(chunks=chunks, source_file=path_obj.name, images=images)

    return f"非構造化ドキュメントとして登録完了（チャンク: {len(chunks)}件, 抽出画像: {len(images)}枚）"
