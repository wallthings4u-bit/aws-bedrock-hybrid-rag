# AWS Bedrock Hybrid RAG（社内マルチモーダル・ハイブリッドRAG基盤）

Amazon Bedrock（Anthropic Claude / Titan Embeddings）、Amazon Polly、ECS on Fargateを活用し、構造化データ・非構造化データ・ドキュメント内画像を統合して回答するマルチモーダル・ハイブリッドRAG WebアプリケーションのREADME全文です。

## 主要構成・機能の概要
- **業務課題の解決**: Excel/CSVなどの数値・集計データ、Word/PDFなどの規程・手順書、さらにドキュメント内の埋め込み画像（ワークフロー図や写真など）を統合検索し、Amazon Pollyによる音声読み上げにも対応します。
- **アーキテクチャ**: パブリックサブネット上のALBとECS on Fargate（Streamlit UI）を起点に、S3（データ・ベクトル・画像保存）、Bedrock（推論・埋め込み）、Polly（音声合成）をセキュアに連携させています。
- **設計のポイント**: 
  - 質問の意図に応じたクエリルーティングとメディアの自動紐付け
  - IAMロールベースのキーレス認証および最小権限設計、レート制限の適用
  - NAT Gatewayの排除やS3活用によるPoC・検証向けの低コスト化
  - 独立モジュール分割とGitHub Actions（Ruff、Pytest、tfsec等）によるCI/CD自動化
- **技術スタック**: AWS (ECS, ALB, Bedrock, Polly, S3, ECR, IAM, VPC)、Terraform、Python 3.12 / Streamlit、Pandas / PyMuPDF等、GitHub Actions。
- **ディレクトリ構成**: `.github/workflows/`、`app/`（Streamlit UI・認証）、`src/`（ローディング・ルーター・RAGエンジン等）、`terraform/`、`tests/` を完備。

## セットアップ・デプロイ手順
1. **インフラ構築**: `terraform/` ディレクトリで `terraform init` および `terraform apply` を実行。
2. **Dockerビルド＆プッシュ**: ECRへのログイン後、イメージをビルド・タグ付けしてプッシュ。
3. **データ投入**: サンプルデータ生成スクリプトおよびデータ解析・ナレッジ登録バッチを実行。
4. **アクセス確認**: ALBの出力URLにブラウザからアクセスし、パスワード認証を経て利用。

## コスト停止方法
- **完全削除（推奨）**: `terraform destroy` を実行してAWSリソースをすべて削除。
- **一時停止**: Terraformでタスク数を `0` に設定してコンテナのみ停止。

※ 本システムの構築ファイル（Terraformコード、Pythonスクリプト、Dockerfile、CI設定など）の完全なコードブロックは、上記の設計・デプロイ仕様に沿って参照元のWebドキュメントからご確認いただけます。
