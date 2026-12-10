#構造化データ登録
# ==============================================================================
# ファイル名: src/rag/structured_ingestor.py
# 概要: Excel / CSV ファイルを抽出し、構造化S3・テーブル検索ストアへ登録するモジュール
# ==============================================================================

from pathlib import Path
from typing import Any, Dict, Optional
import pandas as pd

def ingest_structured_file(
    path_obj: Path,
    hybrid_engine: Any,
    extractors: Optional[Dict[str, Any]] = None
) -> str:
    # 構造化データ（Excel / CSV）を抽出してRAGエンジンへ登録し、結果メッセージを返す
    ext = path_obj.suffix.lower()
    extractors = extractors or {}
    extractor = extractors.get(ext) or extractors.get("table")

    # 1. 専用エクストラクタが指定されている場合
    if extractor is not None and hasattr(extractor, "extract"):
        tables = extractor.extract(str(path_obj))
        total_rows = 0
        for table_name, df in tables.items():
            if hasattr(hybrid_engine, "add_structured_data"):
                hybrid_engine.add_structured_data(table_name, df, source_file=path_obj.name)
            total_rows += len(df)
        return f"構造化データとして登録完了（{total_rows} レコード）"

    # 2. CSVの標準読み込み
    if ext == ".csv":
        try:
            df = pd.read_csv(path_obj, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path_obj, encoding="cp932")

        if hasattr(hybrid_engine, "add_structured_data"):
            hybrid_engine.add_structured_data(path_obj.stem, df, source_file=path_obj.name)
        return f"構造化データとして登録完了（{len(df)} レコード）"

    # 3. Excelの全シート標準読み込み
    excel_sheets = pd.read_excel(path_obj, sheet_name=None)
    total_rows = 0
    for sheet_name, df in excel_sheets.items():
        if not df.empty and hasattr(hybrid_engine, "add_structured_data"):
            hybrid_engine.add_structured_data(f"{path_obj.stem}_{sheet_name}", df, source_file=path_obj.name)
            total_rows += len(df)

    return f"構造化データとして登録完了（{total_rows} レコード）"
