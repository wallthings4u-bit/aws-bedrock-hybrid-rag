# ==============================================================================
# ファイル名: src/rag/unstructured_ingestor.py
# 概要: Word / PDF ファイルを抽出し、文章・画像チャンクを HybridSearchEngine へ登録するモジュール
# ==============================================================================

from pathlib import Path
from typing import Any, Dict, Optional
from src.extractors.docx_extractor import extract_from_docx
from src.extractors.pdf_extractor import extract_from_pdf

def ingest_unstructured_file(
    path_obj: Path,
    hybrid_engine: Any,
    extractors: Optional[Dict[str, Any]] = None
) -> str:
    # Word / PDF ファイルを抽出し、FAISSハイブリッド検索エンジンへ登録する
    ext = path_obj.suffix.lower()
    extractors = extractors or {}
    vision_client = extractors.get("vision")

    if ext == ".docx":
        chunks = extract_from_docx(path_obj, vision_client=vision_client)
    elif ext == ".pdf":
        chunks = extract_from_pdf(path_obj, vision_client=vision_client)
    else:
        chunks = []

    added_count = hybrid_engine.add_chunks(chunks)
    image_count = sum(1 for c in chunks if c.get("image_path") or c.get("images"))
    return f"非構造化ドキュメントとして登録完了（登録チャンク: {added_count}件, 関連画像: {image_count}件）"
