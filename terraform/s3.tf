#S3バケット・暗号化・パブリックアクセス遮断
resource "random_id" "suffix" {
  byte_length = 4
}

# ドキュメント・抽出画像・ベクトルインデックス保存用S3バケット
resource "aws_s3_bucket" "rag_storage" {
  bucket        = "${var.project_name}-${var.environment}-data-${random_id.suffix.hex}"
  force_destroy = true
}

#S3バケットの「バージョニング（世代管理）」を有効にする
resource "aws_s3_bucket_versioning" "rag_storage" {
  bucket = aws_s3_bucket.rag_storage.id
  versioning_configuration {
    status = "Enabled"
  }
}

#S3バケットに保存されるファイルの「自動暗号化（サーバーサイド暗号化）」を設定
resource "aws_s3_bucket_server_side_encryption_configuration" "rag_storage" {
  bucket = aws_s3_bucket.rag_storage.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "rag_storage" {
  bucket = aws_s3_bucket.rag_storage.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
