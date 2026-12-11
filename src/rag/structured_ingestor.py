# ==============================================================================
# ファイル名: src/rag/structured_ingestor.py
# 概要: Excel / CSV ファイルを table_extractor でチャンク化し、HybridSearchEngine へ登録するモジュール
# ==============================================================================

from pathlib import Path
from typing import Any, Dict, Optional
from src.extractors.table_extractor import extract_from_table

def ingest_structured_file(
    path_obj: Path,
    hybrid_engine: Any,
    extractors: Optional[Dict[str, Any]] = None
) -> str:
    # Excel / CSV ファイルを抽出し、FAISSハイブリッド検索エンジンへ登録する
    chunks = extract_from_table(path_obj)
    added_count = hybrid_engine.add_chunks(chunks)
    return f"構造化データとして登録完了（{added_count} チャンク）"
