cat << 'EOF' > src/scripts/destroy_prod.sh
#!/usr/bin/env bash
# ==============================================================================
# ファイル名: src/scripts/destroy_prod.sh
# 概要: .env からID・パスワードを自動読み込みし、Terraform destroy 一発で
#       AWS上の全リソース（S3・ECRの中身を含む）を安全に完全削除するスクリプト
# 全体連携: [.env] -> [Terraform] -> [AWSリソース一括削除]
# 使い方: プロジェクトルートで `bash src/scripts/destroy_prod.sh` を実行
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

echo "⚠️  AWS上の本番リソースをすべて削除します..."
terraform -chdir=terraform destroy -auto-approve

echo "✅ AWSリソースの完全削除が完了しました！"
EOF
