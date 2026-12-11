#!/usr/bin/env bash
# ==============================================================================
# ファイル名: src/scripts/deploy_ecr.sh
# 概要: プロジェクトルートの Dockerfile を元にコンテナイメージを作成し、
#       Terraform が構築した Amazon ECR リポジトリへ自動プッシュするスクリプト
# 全体連携: [Dockerfile] -> (本スクリプトでビルド＆プッシュ) -> [Amazon ECR] -> [ECS Fargate で起動]
# 前提ツール: Terraform / AWS CLI（認証設定済み） / Docker
# 使い方: プロジェクトルートで `bash src/scripts/deploy_ecr.sh` を実行
# ==============================================================================

set -euo pipefail

AWS_REGION="${AWS_REGION:-ap-northeast-1}"

echo "1. TerraformからECRリポジトリのURLを取得しています..."
# terraform/outputs.tf で定義された ecr_repository_url を自動取得
ECR_URL=$(terraform -chdir=terraform output -raw ecr_repository_url)
echo "   対象ECR: ${ECR_URL}"

echo "2. AWS CLI を使用して Amazon ECR へログインしています..."
# AWS CLI で一時認証トークンを発行し、Docker に ECR へのアップロード権限を付与
aws ecr get-login-password --region "${AWS_REGION}" | docker login --username AWS --password-stdin "${ECR_URL}"

echo "3. プロジェクトルートの Dockerfile を読み込んでイメージをビルドしています（linux/amd64）..."
# 末尾の「.」によりプロジェクトルートの Dockerfile を参照し、app/・src/・requirements.txt を固めて
# ECS Fargate で動作する linux/amd64 形式のコンテナイメージを作成する
docker build --platform linux/amd64 -t "${ECR_URL}:latest" .

echo "4. 作成したイメージを Amazon ECR へプッシュしています..."
# プッシュされた :latest イメージを、terraform/ecs.tf で定義された ECS Fargate タスクが自動で取得・起動する
docker push "${ECR_URL}:latest"

echo "✅ ECRへのイメージプッシュが完了しました！"
