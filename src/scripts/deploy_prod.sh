#!/usr/bin/env bash
# ==============================================================================
# ファイル名: src/scripts/deploy_prod.sh
# 概要: .env からID・パスワードを安全に読み込み（$記号等の展開を防止）、
#       Terraform apply 一発でインフラ構築・イメージプッシュ・ECS起動を実行するスクリプト
# 使い方: プロジェクトルートで `bash src/scripts/deploy_prod.sh` を実行
# ==============================================================================

set -euo pipefail

# 1. .env ファイルの存在確認
if [ ! -f ".env" ]; then
  echo "❌ エラー: .env ファイルが見つかりません。.env.example をコピーして作成してください。"
  exit 1
fi

# 2. 仮想環境(.venv)またはシステムのPythonを自動選択
PYTHON_BIN=".venv/bin/python3"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

# 3. Pythonのdotenvで「$」などの記号を展開せず安全に値を取得して TF_VAR_ へセット
export TF_VAR_app_user_id=$($PYTHON_BIN -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("APP_USER_ID", ""), end="")')
export TF_VAR_app_password=$($PYTHON_BIN -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("APP_PASSWORD", ""), end="")')
export TF_VAR_admin_user_id=$($PYTHON_BIN -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("ADMIN_USER_ID", ""), end="")')
export TF_VAR_admin_password=$($PYTHON_BIN -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("ADMIN_PASSWORD", ""), end="")')

# 空文字チェック（万が一読み込めなかった場合はここで安全に停止する）
if [ -z "$TF_VAR_app_user_id" ] || [ -z "$TF_VAR_app_password" ]; then
  echo "❌ エラー: .env から APP_USER_ID または APP_PASSWORD を読み込めませんでした。"
  exit 1
fi

echo "1. Terraform の初期化（terraform init）を実行しています..."
terraform -chdir=terraform init

echo "2. AWSインフラ構築・ECS環境変数の更新を実行しています..."
terraform -chdir=terraform apply -auto-approve

echo "✅ 本番デプロイが完了しました！以下のURLからアクセスできます："
terraform -chdir=terraform output -raw app_url
echo ""
