#出力値定義
output "app_url" {
  description = "WebアプリケーションのアクセスURL"
  value       = "http://${aws_lb.main.dns_name}"
}

output "ecr_repository_url" {
  description = "ECRリポジトリのURL"
  value       = aws_ecr_repository.app.repository_url
}

output "s3_bucket_name" {
  description = "データ保存用S3バケット名"
  value       = aws_s3_bucket.rag_storage.id
}
