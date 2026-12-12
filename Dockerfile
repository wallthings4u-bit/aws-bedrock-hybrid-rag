#ECS on Fargate 本番コンテナ定義
# ==========================================
# マルチモーダル・ハイブリッドRAG基盤 Dockerfile
# ==========================================

FROM python:3.12-slim

# 環境変数の設定
# - PYTHONDONTWRITEBYTECODE: .pycファイルの生成を抑制しイメージサイズを削減
# - PYTHONUNBUFFERED: ログをバッファリングせず即座にCloudWatch Logsへ出力
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 作業ディレクトリの指定
WORKDIR /app

# システムパッケージのインストール
# - fonts-noto-cjk: 日本語PDF生成・画像レンダリング時の文字化け防止
# - curl: コンテナのヘルスチェック用
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-noto-cjk \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Python依存ライブラリのインストール（キャッシュ効率を高めるため先にコピー）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# セキュリティ対策：非rootユーザー（appuser）の作成
RUN useradd -m -u 1000 appuser

# アプリケーションソースコードのコピーとデータ保存用ディレクトリの作成・所有権付与
COPY --chown=appuser:appuser src/ ./src/
COPY --chown=appuser:appuser app/ ./app/
RUN mkdir -p /app/data/documents /app/data/faiss_index \
    && chown -R appuser:appuser /app

# 実行ユーザーを非rootへ切り替え
USER appuser

# コンテナ内で検証用サンプル社内データ4種を事前生成（共有フォルダ一括取り込み用）
RUN python -m src.scripts.generate_sample_data

# Streamlitのデフォルトポートを公開
EXPOSE 8501

# ALBターゲットグループおよびECS用のコンテナヘルスチェック
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Streamlitアプリケーションの起動コマンド
CMD ["streamlit", "run", "app/main.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
