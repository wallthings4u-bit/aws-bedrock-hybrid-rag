#管理者認証が通ったときだけ表示される「ナレッジ登録・管理パネル」
# ==============================================================================
# ファイル名: app/admin_sidebar.py
# 概要: 管理者向けのドキュメント一括取り込み・ファイルアップロード・S3同期UIモジュール
# ==============================================================================

from pathlib import Path
from typing import Any
import streamlit as st

def render_admin_panel(
    pipeline: Any,
    hybrid_engine: Any,
    s3_storage: Any = None,
    docs_dir: str = "data/documents"
) -> None:
    # 管理者専用のデータ格納・インデックス更新パネルをサイドバーに描画する
    st.subheader("📂 社内ナレッジ管理（管理者専用）")

    upload_to_s3 = st.checkbox(
        "Amazon S3 へ原本をバックアップ保存する",
        value=bool(s3_storage and getattr(s3_storage, "bucket_name", "")),
        help="S3バケットが設定されている場合、取り込みと同時にS3へアップロードします。"
    )

    # 1. 共有フォルダ（data/documents/）からの一括読み込み
    if st.button("📥 共有フォルダを一括読込", use_container_width=True, type="primary"):
        target_path = Path(docs_dir)
        target_path.mkdir(parents=True, exist_ok=True)
        with st.spinner(f"{docs_dir} 内のファイルを解析・振り分け中..."):
            result = pipeline.ingest_directory(str(target_path), upload_to_s3=upload_to_s3)
            if hasattr(hybrid_engine, "save_index"):
                hybrid_engine.save_index()
        st.success(f"完了: 成功 {result.get('success_count', 0)}件 / 失敗 {result.get('failed_count', 0)}件")

    st.divider()

    # 2. ドラッグ＆ドロップによる個別ファイル登録
    uploaded_files = st.file_uploader(
        "ファイルを直接追加（PDF / Word / Excel / CSV）",
        type=["pdf", "docx", "xlsx", "csv"],
        accept_multiple_files=True
    )

    if uploaded_files and st.button("⬆️ アップロードファイルを登録", use_container_width=True):
        save_dir = Path(docs_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        success_files = 0

        with st.spinner("アップロードファイルを解析・格納中..."):
            for uf in uploaded_files:
                dest_path = save_dir / uf.name
                dest_path.write_bytes(uf.getbuffer())
                res = pipeline.ingest_file(str(dest_path), upload_to_s3=upload_to_s3)
                if res.get("status") == "success":
                    success_files += 1

            if hasattr(hybrid_engine, "save_index"):
                hybrid_engine.save_index()

        st.success(f"{success_files} 件のファイルをナレッジベースへ登録しました。")

    st.divider()

    # 3. インデックス初期化ボタン
    if st.button("🗑️ ローカルインデックスを初期化", use_container_width=True):
        if hasattr(hybrid_engine, "clear_index"):
            hybrid_engine.clear_index()
            st.warning("インデックスを初期化しました。")
