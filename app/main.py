# ==============================================================================
# ファイル名: app/main.py
# 概要: 社内AIヘルプデスクのメインStreamlitアプリケーション（画面描画・ルーティング・Polly音声応答）
# ==============================================================================

import sys
from pathlib import Path
import streamlit as st

# プロジェクトルートをPythonパスに追加
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.admin_sidebar import render_admin_panel
from app.auth import check_user_authentication, render_admin_auth_toggle
from app.response_builder import build_ai_response
from src.aws.polly_speech import PollySpeechSynthesizer
from src.aws.s3_storage import S3DocumentStorage
from src.bedrock.generator import BedrockGenerator
from src.config import AppConfig
from src.rag.hybrid_engine import HybridSearchEngine
from src.rag.ingest_pipeline import IngestPipeline
from src.rag.query_router import QueryRouter

# ページ基本設定
st.set_page_config(
    page_title="社内AIヘルプデスク | Hybrid RAG",
    page_icon="🤖",
    layout="wide"
)

@st.cache_resource
def init_system_components() -> dict:
    # アプリ起動時にRAGエンジン・ルーター・Bedrock・AWSクライアントを一度だけ初期化する
    config = AppConfig()
    engine = HybridSearchEngine(index_dir=config.index_dir)
    engine.load_index()

    router = QueryRouter()
    pipeline = IngestPipeline(hybrid_engine=engine)
    generator = BedrockGenerator(region_name=config.aws_region)
    polly = PollySpeechSynthesizer(region_name=config.aws_region)
    s3_storage = S3DocumentStorage(bucket_name=config.s3_bucket_name, region_name=config.aws_region)

    return {
        "config": config,
        "engine": engine,
        "router": router,
        "pipeline": pipeline,
        "generator": generator,
        "polly": polly,
        "s3": s3_storage
    }

def render_references(search_results: list[dict]) -> None:
    # 参照した元のドキュメント（根拠）を折りたたみパネル内にスッキリ表示する
    if not search_results:
        return

    with st.expander("📄 参照した根拠ドキュメント（クリックで原文を表示）", expanded=False):
        for idx, item in enumerate(search_results, start=1):
            source = item.get("source") or item.get("source_file", "社内資料")
            content = item.get("content") or item.get("text", "")
            st.markdown(f"**【根拠 {idx}：{source}】**")
            st.caption(content)

def main() -> None:
    # 1. 一般使用者ログイン認証
    if not check_user_authentication():
        return

    components = init_system_components()
    config = components["config"]
    engine = components["engine"]
    router = components["router"]
    pipeline = components["pipeline"]
    generator = components["generator"]
    polly = components["polly"]
    s3_storage = components["s3"]

    # 2. サイドバー（音声設定・管理者パネル）
    with st.sidebar:
        st.header("⚙️ ヘルプデスク設定")
        enable_voice = st.toggle("🔊 Amazon Polly 音声読み上げを有効化", value=False)
        st.divider()

        is_admin = render_admin_auth_toggle()
        if is_admin:
            st.divider()
            render_admin_panel(
                pipeline=pipeline,
                hybrid_engine=engine,
                s3_storage=s3_storage,
                docs_dir=f"{config.data_dir}/documents"
            )

        st.divider()
        if st.button("ログアウト", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state["is_admin"] = False
            st.rerun()

    # 3. メインチャット画面
    st.title("🤖 社内AIヘルプデスク（マルチモーダル・ハイブリッドRAG）")
    st.caption("社内規程（Word/PDF）・集計データ（Excel/CSV）・ドキュメント内図表を横断検索し、音声応答にも対応します。")

    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    # 過去の会話履歴を再描画
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("route_info"):
                st.caption(f"🧭 検索ルート: `{msg['route_info']['route']}` — {msg['route_info']['reason']}")
            if msg.get("references"):
                render_references(msg["references"])
            for img_path in msg.get("images", []):
                if Path(img_path).exists():
                    st.image(img_path, caption=Path(img_path).name, width=420)
            if msg.get("audio_bytes"):
                st.audio(msg["audio_bytes"], format="audio/mp3")

    # 4. ユーザーからの新しい質問入力
    if prompt := st.chat_input("質問を入力してください（例：リモートワークの申請期限は？ / 営業部の人数は？）"):
        st.session_state["messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("質問内容を解析し、最適な社内ナレッジから回答を生成中..."):
                route_info = router.route(prompt)
                results = engine.search(prompt, top_k=config.top_k_results)
                answer_text = build_ai_response(generator, prompt, results, st.session_state["messages"])

                image_paths = [
                    r.get("image_path") for r in results
                    if r.get("image_path") and Path(r.get("image_path")).exists()
                ]

                audio_bytes = None
                if enable_voice:
                    audio_bytes = polly.synthesize_mp3(answer_text)

            st.markdown(answer_text)
            st.caption(f"🧭 検索ルート: `{route_info['route']}` — {route_info['reason']}")
            render_references(results)

            for img_path in image_paths:
                st.image(img_path, caption=Path(img_path).name, width=420)

            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")

            st.session_state["messages"].append({
                "role": "assistant",
                "content": answer_text,
                "route_info": route_info,
                "references": results,
                "images": image_paths,
                "audio_bytes": audio_bytes
            })

if __name__ == "__main__":
    main()
