# 🧠 AWS Bedrock Hybrid RAG（社内マルチモーダル・ハイブリッドRAG基盤）

Amazon Bedrock（Anthropic Claude / Titan Embeddings）、Amazon Polly、ECS on Fargate を活用し、社内に混在する構造化データ（Excel / CSV）・非構造化データ（Word / PDF）・ドキュメント内の埋め込み画像（ワークフロー図・写真等）を統合検索して回答するマルチモーダル・ハイブリッドRAG Webアプリケーションです。Amazon Polly による音声読み上げにも対応しています。

**💡 開発背景（社内混在データの正確な活用と高い機密性を両立したAI FAQ基盤）**
実際の企業現場では、業務に必要なナレッジが **Excel・CSV（数値・集計表）** や **Word・PDF（社内規程・業務マニュアル・図表）** など、異なるファイル形式で社内に散在しています。これらを汎用的な外部AIサービスにそのままアップロードすることは情報漏洩リスクの観点から難しく、また単一の検索手法だけでは「数値の正確な集計」と「規程・図表の文脈理解」を両立できませんでした。
本プロジェクトでは、**自社AWS環境内で完結する高いネットワーク・データ機密性** を確保した上で、混在するファイル群を形式ごとに自動解析・統合するハイブリッドRAGを構築し、正確性の高い社内AI FAQツールを実現しています。

## 1. ワークフロー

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

    %% 【2段目（真ん中）】② 質問フロー：ID/PW認証・クエリルーターによる3種S3への振り分け検索
    subgraph Row2 ["② 質問フロー：利用者認証・クエリルーターによる対象S3の自動選択・検索"]
        direction LR
        User_In(["👤 使用者"]):::user -->|ID/PWログイン| Auth_U["🔐 利用者認証<br/>auth.py / .env"]:::core
        Auth_U -->|質問入力| UI_In["💻 Streamlit UI<br/>app/"]:::user
        UI_In -->|意図解析| Router["🧭 クエリルーター<br/>query_router.py"]:::core
        Router -->|数値・集計| S3_Struct_Q[("🗄️ 構造化S3<br/>Excel / CSV")]:::store
        Router -->|規程・手順| S3_Text_Q[("🗄️ 文章ベクトルS3<br/>Word / PDF")]:::store
        Router -->|図表・写真| S3_Img_Q[("🗄️ 画像S3<br/>抽出図表・メディア")]:::store
    end

    %% 【1段目（一番上）】① 管理者フロー：管理者認証・ファイル配置・3種S3への自動振り分け格納
    subgraph Row1 ["① 管理者フロー：管理者認証・ナレッジ配置・種類別の自動振り分け格納"]
        direction LR
        Admin(["🛠️ 管理者"]):::admin -->|管理者ID/PW| Auth_A["🔐 管理者認証<br/>auth.py / .env"]:::core
        Auth_A -->|ファイル配置| Folder[("📂 共有フォルダ<br/>data/documents/")]:::admin
        Folder -->|一括読込| Ingest["📥 取込・抽出パイプライン<br/>ingest_pipeline.py"]:::core
        Ingest -->|表データ| S3_Struct_In[("🗄️ 構造化S3<br/>Excel / CSV")]:::store
        Ingest -->|文章チャンク| S3_Text_In[("🗄️ 文章ベクトルS3<br/>Word / PDF")]:::store
        Ingest -->|埋め込み図表| S3_Img_In[("🗄️ 画像S3<br/>抽出図表・メディア")]:::store
    end
```

### 処理の流れ（動作順）

1. **ナレッジ配置・種別ごとの自動抽出＆格納（管理者フロー）**
   管理者が共有フォルダ（`data/documents/`）や管理画面からファイルを投入すると、`ingest_pipeline.py` が形式を自動判別します。Excel / CSV は構造化テーブルとして、Word / PDF の本文はチャンク分割後に Bedrock Titan Embeddings でベクトル化して、ドキュメント内の埋め込み画像は Bedrock Claude Vision でテキスト解説を付与した上で S3 および FAISS インデックスへ格納します。
2. **クエリルーティングによる意図分類と検索（使用者フロー）**
   使用者が Streamlit UI から質問を入力すると、`query_router.py` が質問文を分析し、`structured`（数値・集計検索）、`unstructured`（規程・マニュアル検索）、`hybrid`（横断検索）のいずれかに自動ルーティングします。
3. **統合推論とマルチモーダル回答・音声合成（回答フロー）**
   `hybrid_engine.py` がベクトル検索とキーワードスコアを組み合わせて根拠データを抽出し、Amazon Bedrock（Claude）が自然な日本語回答を生成します。関連する図表画像がある場合は画面上に並べて表示し、希望に応じて Amazon Polly で音声合成（MP3）してブラウザ上で再生できます。

## 📊 アプリケーション画面イメージ

### Streamlit チャット・ハイブリッド検索画面（規程抽出＆構造化集計）

![社内AIヘルプデスク チャット画面](docs/images/streamlit_app_demo.png)


## 2. 技術スタック

本システムで使用している主な技術・サービスの一覧です。

| カテゴリ | 採用技術 / サービス | 用途・役割 |
| :--- | :--- | :--- |
| **生成AI・音声 (AWS)** | Amazon Bedrock (Claude / Titan Embeddings), Amazon Polly | 自然言語による回答生成、文章ベクトル化、埋め込み画像の解析、MP3音声合成 |
| **インフラ・実行基盤 (AWS)** | ECS on Fargate, ALB, Amazon S3, Amazon ECR, IAM, VPC | コンテナ実行環境、負荷分散、原本・画像・インデックス保管、キーレス最小権限認証 |
| **フロントエンド・アプリ** | Python 3.12, Streamlit, FAISS | 認証付きチャットUI、管理者ナレッジ登録パネル、高速ハイブリッドベクトル検索 |
| **ドキュメント解析** | Pandas, OpenPyXL, python-docx, PyMuPDF (fitz) | Excel / CSV の集計抽出、Word / PDF のテキスト・表・埋め込み画像抽出 |
| **IaC（インフラ構築）** | Terraform | VPC・ALB・ECS・S3・ECR・IAM リソースのコード管理と再現性担保 |
| **CI・品質管理** | GitHub Actions, Ruff, Pytest, tfsec | プッシュ・PR時の静的解析、単体テスト自動実行、Terraformセキュリティスキャン |

## 3. 💡 設計のこだわり（アーキテクチャ選定理由）

1. **自社AWS環境内で完結する高い機密性とセキュリティ設計**
   社内の機密文書や社員データを外部の汎用AIサービスへ渡さず、自社AWS環境内の Amazon Bedrock（モデル学習に利用されない設定）と S3 で完結させています。また、ECS タスクロールによるキーレス認証、定数時間比較（`hmac.compare_digest`）による2段階パスワード認証（一般利用者／管理者）を実装し、情報漏洩リスクを抑えています。
2. **クエリルーティングによる「正確集計」と「文脈・図表理解」の両立**
   `query_router.py` にて質問の意図を `structured`（数値・集計）、`unstructured`（規程・マニュアル・図表）、`hybrid`（横断）に自動分類します。表データの件数や合計は構造化データから正確に抽出し、規程やワークフロー図はベクトル検索と Claude Vision の画像解説を組み合わせて回答することで、ハルシネーション（誤回答）を低減しています。
3. **NAT Gateway を排除した低コスト構成と消し忘れ防止のクリーンアップ設計**
   検証環境や小規模導入で月額固定費が高くなりやすい NAT Gateway を省き、パブリックサブネット上の ALB ＋ ECS Fargate 構成と S3 ストレージ中心の設計とすることで、維持コストを最小限に抑えています。また、S3 や ECR にデータが残った状態でも `terraform destroy` 一発で中身ごと完全に削除できる設定を組み込み、検証後のリソース消し忘れによる無駄な課金を防止しています。
4. **AWS未接続でも動作する自動代替機能と、機能ごとのファイル分割**
   `app/response_builder.py` に、AWS（Bedrock）へ接続できない環境でも手元の Python 処理へ自動で切り替えて集計・要点抽出を行う代替機能（フォールバック）を備えています。これにより、AWS課金が発生しない手元のPC環境だけでも画面操作や検索・集計の検証が可能です。また、機能ごとに小規模ファイルへ分割し、GitHub Actions（Ruff / Pytest / tfsec）で品質を自動検証しています。

## 4. ディレクトリ構成

リポジトリの主要なフォルダおよびファイルの構成は以下の通りです。

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions (Ruff・Pytest・tfsec 自動検証CI)
├── app/                            # Streamlit Webアプリケーション層
│   ├── main.py                     # メインチャット画面・音声/画像マルチモーダル表示
│   ├── auth.py                     # 一般利用者・管理者の2段階パスワード認証
│   ├── admin_sidebar.py            # 管理者用ナレッジ一括取り込みサイドバー
│   └── response_builder.py         # Bedrock回答生成およびローカル自動集計代替処理
├── src/                            # コアロジック・AWS連携層
│   ├── config.py                   # .env読み込み・AWSリソース名・モデルID・検索設定管理
│   ├── aws/
│   │   ├── polly_speech.py         # Amazon Polly による日本語MP3音声合成
│   │   └── s3_storage.py           # Amazon S3 への原本・抽出画像・インデックス保存
│   ├── bedrock/
│   │   ├── embedder.py             # Titan Embeddings によるテキストベクトル化
│   │   ├── generator.py            # Claude による根拠付き日本語回答生成
│   │   └── vision.py               # Claude Vision によるドキュメント内画像の解析・解説化
│   ├── extractors/
│   │   ├── chunker.py              # オーバーラップ付きテキストチャンク分割
│   │   ├── docx_extractor.py       # Word (.docx) からの本文・表・埋め込み画像抽出
│   │   ├── pdf_extractor.py        # PDF (.pdf) からのページテキスト・埋め込み画像抽出
│   │   └── table_extractor.py      # Excel (.xlsx) / CSV からの集計用レコード抽出
│   ├── rag/
│   │   ├── hybrid_engine.py        # FAISSベクトル検索＋キーワードスコア統合検索エンジン
│   │   ├── ingest_pipeline.py      # 共有フォルダ・アップロードファイルの一括取り込み窓口
│   │   ├── query_router.py         # LLM判定とルールベース判定を統合するクエリルーター
│   │   ├── router_rules.py         # ルーティング用キーワード辞書・LLMプロンプト定義
│   │   ├── rule_based_router.py    # キーワード一致による高速検索ルート判定ロジック
│   │   ├── structured_ingestor.py  # Excel / CSV の構造化データ登録処理
│   │   └── unstructured_ingestor.py # Word / PDF の文章・画像データ登録処理
│   └── scripts/
│       ├── deploy_ecr.sh           # ECRへのDockerイメージ自動ビルド＆プッシュ用スクリプト
│       ├── deploy_prod.sh          # .env連携による本番環境一括デプロイスクリプト
│       ├── destroy_prod.sh         # .env連携によるAWS全リソース完全削除スクリプト
│       ├── generate_sample_data.py # 検証用サンプル社内データ4種の一括生成エントリー
│       ├── sample_structured.py    # サンプル Excel・CSV データ生成モジュール
│       └── sample_unstructured.py  # サンプル Word・PDF（図表入り）データ生成モジュール
├── terraform/                      # AWSインフラ定義 (VPC/ALB/ECS/ECR/S3/IAM)
│   ├── alb.tf                      # ALB・リスナー・ターゲットグループ定義
│   ├── ecr.tf                      # ECRリポジトリ・イメージビルド連携
│   ├── ecs.tf                      # ECSクラスター・Fargateタスク定義
│   ├── iam.tf                      # タスクロール・最小権限IAMポリシー
│   ├── main.tf                     # プロバイダー・共通設定
│   ├── network.tf                  # VPC・サブネット・SG定義
│   ├── outputs.tf                  # 公開URL (app_url) 等の出力定義
│   ├── s3.tf                       # 原本・抽出画像・インデックス用S3
│   └── variables.tf                # 認証情報・リージョン等の入力変数
├── tests/                          # Pytest 単体テスト一式
│   ├── test_app_logic.py           # ID/PW認証およびAI回答・フォールバックの単体テスト
│   ├── test_ingestor.py            # チャンク分割および取り込みパイプラインの単体テスト
│   └── test_query_router.py        # クエリルーターの意図分類・フォールバック単体テスト
├── .env.example                    # 会社運用用 ID・パスワード・AWS設定テンプレート
├── .gitignore                      # Git管理対象外（.env・.venv等）の除外設定
├── Dockerfile                      # ECS Fargate 実行用コンテナ定義
├── .dockerignore                   # Dockerビルド時の不要ファイル除外設定
├── requirements-dev.txt            # 開発・テスト・Lint用 Python 依存パッケージ
├── requirements.txt                # 本番実行用 Python 依存パッケージ
└── README.md                       # プロジェクト概要・アーキテクチャ・手順書
```

## 5. 🚀 使用方法

### 0. 前提条件（必要環境）

実行環境に合わせて、以下のツールがインストールされていることを前提としています。

- **ローカルデモのみ試す場合**
  - Python 3.12 以上
- **AWS 本番環境へデプロイする場合（上記に加えて必要）**
  - Terraform 1.9 以上
  - Docker（イメージビルド・プッシュ用）
  - AWS CLI（有効な認証情報・IAM権限が設定済みであること）

---

### 1. ローカル環境での動作確認（AWS課金なし・デモモード対応）

AWS環境を構築しなくても、手元のPC環境と内蔵の自動代替処理（フォールバック）を使って、ログイン認証・ファイル取り込み・検索・回答生成まで一連の画面動作をすぐに試すことができます。

**① 初回セットアップと検証用サンプルデータの生成**

仮想環境を作成してパッケージを導入し、検証用の社内サンプルデータ4種（Excel / CSV / Word / PDF）を `data/documents/` に生成します。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.scripts.generate_sample_data
```
### 2. AWS 本番環境構築（管理者・利用者手順）

**① 環境変数の準備と起動（構築担当）**

ローカル検証を省く場合は、先に設定雛形をコピーし、利用者・管理者の各認証値を記入してください。

```bash
cp .env.example .env
```

記入が終わったら、一括スクリプトでインフラ作成からコンテナ稼働まで実行します。

```bash
bash src/scripts/deploy_prod.sh
```

**② アクセス先アドレスの取得（構築担当）**

稼働中環境のアドレスを調べたいときは、手元の端末で次を実行します。

```bash
terraform -chdir=terraform output -raw app_url
```

表示されたアドレスと一般向けの認証情報を、利用するメンバーへ伝えます。

**③ 画面を開く手順（利用メンバー）**

1. ブラウザ上部の入力欄へ、共有されたアドレスを入れて開きます。
2. 一般向けのID・パスワードで画面へ入ります。
3. 使い始めのみ、管理担当が左メニューから管理者認証を行い、初期文書を登録します。

### 3. リソースの停止・削除方法（コスト管理）

利用後は不要なAWS課金を防ぐため、削除用スクリプトで全リソースをまとめて削除してください。S3やECRにデータが残っていても中身ごと一括削除できます。

- **完全削除（推奨）**：`.env` を読み込んでAWS上の全リソースを削除します。
  ```bash
  bash src/scripts/destroy_prod.sh
  ```
- **一時停止（コンテナ課金のみ停止）**：AWSマネジメントコンソールやCLIから、ECSサービスのタスク数を `0` に変更します。

