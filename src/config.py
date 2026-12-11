# ==========================================
# アプリケーション設定管理モジュール
# ==========================================
# .env ファイルおよび環境変数を読み込み、AWSリソース名や
# Amazon BedrockのモデルID、RAG検索パラメータを一元管理します。

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# プロジェクトルートの .env ファイルが存在する場合は自動で環境変数へ読み込む
load_dotenv()

# アプリケーション全体で共有する不変（イミュータブル）な設定クラス
@dataclass(frozen=True)
class AppConfig:
    # --- AWS 基本設定 ---
    aws_region: str = os.getenv("AWS_REGION", "ap-northeast-1")
    s3_bucket_name: str = os.getenv("S3_BUCKET_NAME", "")

    # --- Amazon Bedrock モデルID設定 ---
    # テキスト生成・画像解析（マルチモーダル）用モデル（Claude 3.5 Sonnet v2）
    llm_model_id: str = os.getenv(
        "BEDROCK_LLM_MODEL_ID",
        "apac.anthropic.claude-3-5-sonnet-20241022-v2:0",
    )
    # テキストベクトル化（Embedding）用モデル（Titan Text Embeddings V2）
    embed_model_id: str = os.getenv(
        "BEDROCK_EMBED_MODEL_ID",
        "amazon.titan-embed-text-v2:0",
    )

    # --- Amazon Polly 音声合成設定 ---
    # 日本語ニューラル音声（Takumi または Kazuha）
    polly_voice_id: str = os.getenv("POLLY_VOICE_ID", "Kazuha")
    polly_engine: str = os.getenv("POLLY_ENGINE", "neural")

    # --- RAG・ドキュメント分割（チャンキング）設定 ---
    chunk_size: int = int(os.getenv("RAG_CHUNK_SIZE", "800"))
    chunk_overlap: int = int(os.getenv("RAG_CHUNK_OVERLAP", "150"))
    top_k_results: int = int(os.getenv("RAG_TOP_K", "4"))

    # --- ローカル一時保存・サンプルデータディレクトリ ---
    data_dir: str = os.getenv("LOCAL_DATA_DIR", "data")
    index_dir: str = os.getenv("LOCAL_INDEX_DIR", "data/faiss_index")

# アプリケーション全体でインポートして使用するシングルトンインスタンス
config = AppConfig()
