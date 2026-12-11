#ECRリポジトリ・ライフサイクルポリシー・Dockerイメージ自動ビルド＆プッシュ
resource "aws_ecr_repository" "app" {
  name                 = "${var.project_name}-${var.environment}"
  image_tag_mutability = "MUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "app" {
  repository = aws_ecr_repository.app.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "最新の3イメージのみ保持し古いイメージを削除する"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 3
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# ==============================================================================
# ECR作成完了後に自動でDockerイメージをビルド＆プッシュする連携リソース
# これにより terraform apply 1回だけでイメージプッシュからECS起動まで一斉実行できる
# ==============================================================================
resource "null_resource" "docker_build_and_push" {
  # Dockerfile やアプリコードが変更された場合にも再ビルド＆プッシュを実行する
  triggers = {
    ecr_repository_url = aws_ecr_repository.app.repository_url
    dockerfile_hash    = filemd5("${path.module}/../Dockerfile")
    requirements_hash  = filemd5("${path.module}/../requirements.txt")
  }

  provisioner "local-exec" {
    working_dir = "${path.module}/.."
    command     = <<-EOT
      aws ecr get-login-password --region ${var.aws_region} | docker login --username AWS --password-stdin ${aws_ecr_repository.app.repository_url}
      docker build --platform linux/amd64 -t ${aws_ecr_repository.app.repository_url}:latest .
      docker push ${aws_ecr_repository.app.repository_url}:latest
    EOT
  }

  depends_on = [aws_ecr_repository.app]
}
