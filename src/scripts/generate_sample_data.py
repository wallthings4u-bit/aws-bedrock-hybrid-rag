# ==============================================================================
# ファイル名: src/scripts/generate_sample_data.py
# 概要: 動作確認用の疑似社内データ（CSV / Excel / Word / PDF）を data/documents/ へ一括生成するスクリプト
# ==============================================================================

from pathlib import Path
from src.scripts.sample_structured import create_sample_csv, create_sample_excel
from src.scripts.sample_unstructured import create_sample_pdf, create_sample_word

def main() -> None:
    # 共有フォルダ（data/documents/）へ全サンプルファイルを生成するメイン処理
    output_dir = Path("data/documents")
    output_dir.mkdir(parents=True, exist_ok=True)

    create_sample_csv(output_dir)
    create_sample_excel(output_dir)
    create_sample_word(output_dir)
    create_sample_pdf(output_dir)
    print("すべてのサンプル社内データの生成が完了しました（出力先: data/documents/）。")

if __name__ == "__main__":
    main()
