#!/usr/bin/env bash
# ==============================================================================
# ファイル名: src/scripts/deploy_prod.sh
# 概要: .env からID・パスワードを自動読み込みし、Terraform apply 一発で
#       AWSインフラ構築・Dockerビルド＆ECRプッシュ・ECS起動を一斉実行するスクリプト
# 全体連携: [.env] -> [Terraform] -> [Dockerfileビルド＆ECRプッシュ] -> [ECS Fargate起動]
# 使い方: プロジェクトルートで `bash src/scripts/deploy_prod.sh` を実行
# ==============================================================================

set -euo pipefail

# 1. .env ファイルの存在確認と読み込み
if [ ! -f ".env" ]; then
  echo "❌ エラー: .env ファイルが見つかりません。.env.example をコピーして作成してください。"
  exit 1
fi

set -a
source .env
set +a

# 2. Terraform 用の環境変数（TF_VAR_...）へ自動マッピング
export TF_VAR_app_user_id="${APP_USER_ID}"
export TF_VAR_app_password="${APP_PASSWORD}"
export TF_VAR_admin_user_id="${ADMIN_USER_ID}"
export TF_VAR_admin_password="${ADMIN_PASSWORD}"

echo "1. Terraform の初期化（terraform init）を実行しています..."
terraform -chdir=terraform init

echo "2. AWSインフラ構築・ECRイメージビルド＆プッシュ・ECS起動を一斉実行しています..."
terraform -chdir=terraform apply -auto-approve

echo "✅ 本番デプロイが完了しました！以下のURLからアクセスできます："
terraform -chdir=terraform output -raw app_url
echo ""
