# ==========================================
# Excel・CSV 構造化データ抽出モジュール
# ==========================================
# pandasを使用してExcel（全シート）およびCSVのレコードデータと
# 数値列の基本統計情報（合計・平均など）を抽出し、検索可能なテキストに変換します。

from pathlib import Path
from typing import Any
import pandas as pd

from src.extractors.chunker import split_text_into_chunks

# DataFrameを検索しやすい行テキストと統計サマリーに変換する内部関数
def _dataframe_to_chunks(df: pd.DataFrame, source_name: str, location_label: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if df.empty:
        return results

    # 欠損値を空文字に置換
    cleaned_df = df.fillna("")

    # 1. 数値列が存在する場合は自動集計サマリーを生成（ハイブリッド検索の集計質問対策）
    numeric_df = df.select_dtypes(include="number")
    if not numeric_df.empty:
        summary_lines = [f"【{location_label} 数値データ集計サマリー（全{len(df)}件）】"]
        for col in numeric_df.columns:
            col_sum = numeric_df[col].sum()
            col_mean = numeric_df[col].mean()
            summary_lines.append(f"- {col}: 合計 = {col_sum:,.2f} / 平均 = {col_mean:,.2f}")

        results.append({
            "source": source_name,
            "location": f"{location_label}（集計サマリー）",
            "content": "\n".join(summary_lines),
            "content_type": "table_summary",
        })

    # 2. 各行を「列名: 値」のペアに変換してチャンク分割
    row_lines: list[str] = []
    columns = [str(c) for c in cleaned_df.columns]
    for row_idx, row in cleaned_df.iterrows():
        pairs = [f"{col}: {row[col]}" for col in columns if str(row[col]).strip() != ""]
        if pairs:
            row_lines.append(f"行{int(row_idx) + 1}: " + " / ".join(pairs))

    full_rows_text = "\n".join(row_lines)
    for chunk in split_text_into_chunks(full_rows_text):
        results.append({
            "source": source_name,
            "location": location_label,
            "content": chunk,
            "content_type": "table",
        })

    return results

# Excel（.xlsx / .xls）またはCSVファイルを解析し、チャンク情報の辞書リストを返します
def extract_from_table(file_path: str | Path) -> list[dict[str, Any]]:
    path = Path(file_path)
    source_name = path.name
    ext = path.suffix.lower()
    results: list[dict[str, Any]] = []

    if ext == ".csv":
        df = pd.read_csv(path)
        results.extend(_dataframe_to_chunks(df, source_name, "CSVデータ"))
    elif ext in (".xlsx", ".xls"):
        # Excelの全シートを読み込む
        sheets: dict[str, pd.DataFrame] = pd.read_excel(path, sheet_name=None)
        for sheet_name, df in sheets.items():
            results.extend(_dataframe_to_chunks(df, source_name, f"シート: {sheet_name}"))

    return results
