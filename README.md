# AWS Bedrock Hybrid RAG（社内マルチモーダル・ハイブリッドRAG基盤）

Amazon Bedrock（Anthropic Claude / Titan Embeddings）、Amazon Polly、ECS on Fargateを活用し、構造化データ・非構造化データ・ドキュメント内画像を統合して回答するマルチモーダル・ハイブリッドRAG Webアプリケーションです。

## 主要構成・機能の概要
- **業務課題の解決**: Excel/CSVなどの数値・集計データ、Word/PDFなどの規程・手順書、さらにドキュメント内の埋め込み画像（ワークフロー図や写真など）を統合検索し、Amazon Pollyによる音声読み上げにも対応します。
- **アーキテクチャ**: パブリックサブネット上のALBとECS on Fargate（Streamlit UI）を起点に、S3（データ・ベクトル・画像保存）、Bedrock（推論・埋め込み）、Polly（音声合成）をセキュアに連携させています。
- **設計のポイント**: 
  - 質問の意図に応じたクエリルーティングとメディアの自動紐付け
  - IAMロールベースのキーレス認証および最小権限設計、レート制限の適用
  - NAT Gatewayの排除やS3活用によるPoC・検証向けの低コスト化
  - 独立モジュール分割とGitHub Actions（Ruff、Pytest、tfsec等）によるCI/CD自動化
- **技術スタック**: AWS (ECS, ALB, Bedrock, Polly, S3, ECR, IAM, VPC)、Terraform、Python 3.12 / Streamlit、Pandas / PyMuPDF等、GitHub Actions。
- **ディレクトリ構成**: `.github/workflows/`、`app/`（Streamlit UI・認証）、`src/`（ローディング・ルーター・RAGエンジン等）、`scripts/`（サンプル生成）、`terraform/`、`tests/` を完備。

## モジュール構成・処理フロー関連図

```mermaid
flowchart LR
    %% スタイル定義
    classDef admin fill:#fef2f2,stroke:#ef4444,stroke-width:1.5px,color:#7f1d1d,rx:8,ry:8
    classDef user fill:#eff6ff,stroke:#3b82f6,stroke-width:1.5px,color:#1e3a8a,rx:8,ry:8
    classDef core fill:#f0fdf4,stroke:#22c55e,stroke-width:1.5px,color:#14532d,rx:8,ry:8
    classDef store fill:#fff7ed,stroke:#f97316,stroke-width:1.5px,color:#7c2d12,rx:8,ry:8
    classDef ai fill:#f5f3ff,stroke:#8b5cf6,stroke-width:1.5px,color:#4c1d95,rx:8,ry:8

    %% 【3段目（一番下）】③ 回答フロー：3種データの統合・マルチモーダル回答生成
    subgraph Row3 ["③ 回答フロー：抽出データの統合推論・図表＆音声レスポンス"]
        direction LR
        Engine["🧠 統合検索エンジン<br/>hybrid_engine.py"]:::core -->|根拠・数値を統合| Bedrock["🤖 Amazon Bedrock<br/>Claude 回答生成"]:::ai
        Bedrock -->|回答テキスト| Polly["🔊 Amazon Polly<br/>音声合成"]:::ai
        Polly -->|テキスト + 図表 + 音声| UI_Out["💻 Streamlit UI<br/>マルチモーダル表示"]:::user
        UI_Out -->|回答確認・再生| User_Out(["👤 使用者"]):::user
    end

    %% 【2段目（真ん中）】② 質問フロー：クエリルーターによる3種S3への振り分け検索
    subgraph Row2 ["② 質問フロー：クエリルーターによる対象S3の自動選択・検索"]
        direction LR
        User_In(["👤 使用者"]):::user -->|質問入力| UI_In["💻 Streamlit UI<br/>app/"]:::user
        UI_In -->|意図解析| Router["🧭 クエリルーター<br/>query_router.py"]:::core
        Router -->|数値・集計| S3_Struct_Q[("🗄️ 構造化S3<br/>Excel / CSV")]:::store
        Router -->|規程・手順| S3_Text_Q[("🗄️ 文章ベクトルS3<br/>Word / PDF")]:::store
        Router -->|図表・写真| S3_Img_Q[("🗄️ 画像S3<br/>抽出図表・メディア")]:::store
    end

    %% 【1段目（一番上）】① 管理者フロー：ファイル配置・3種S3への自動振り分け格納
    subgraph Row1 ["① 管理者フロー：ナレッジ配置・種類別の自動振り分け格納"]
        direction LR
        Admin(["🛠️ 管理者"]):::admin -->|ファイル配置| Folder[("📂 共有フォルダ<br/>data/documents/")]:::admin
        Folder -->|一括読込| Ingest["📥 取込・抽出パイプライン<br/>ingest_pipeline.py"]:::core
        Ingest -->|表データ| S3_Struct_In[("🗄️ 構造化S3<br/>Excel / CSV")]:::store
        Ingest -->|文章チャンク| S3_Text_In[("🗄️ 文章ベクトルS3<br/>Word / PDF")]:::store
        Ingest -->|埋め込み図表| S3_Img_In[("🗄️ 画像S3<br/>抽出図表・メディア")]:::store
    end
```

## セットアップ・デプロイ手順
1. **インフラ構築**: `terraform/` ディレクトリで `terraform init` および `terraform apply` を実行。
2. **Dockerビルド＆プッシュ**: ECRへのログイン後、イメージをビルド・タグ付けしてプッシュ。
3. **データ投入**: サンプルデータ生成スクリプトおよびデータ解析・ナレッジ登録バッチを実行。
4. **アクセス確認**: ALBの出力URLにブラウザからアクセスし、パスワード認証を経て利用。

## コスト停止方法
- **完全削除（推奨）**: `terraform destroy` を実行してAWSリソースをすべて削除。
- **一時停止**: Terraformでタスク数を `0` に設定してコンテナのみ停止。
