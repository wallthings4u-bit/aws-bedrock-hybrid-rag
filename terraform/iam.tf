#IAMロール・最小権限ポリシー
# ==============================================================================
# 1. ECSタスク実行ロール（Execution Role）
#    役割：AWS（ECS基盤）がコンテナを起動・維持するために使用する権限
#    用途：ECRからDockerイメージをダウンロードする、CloudWatch Logsへログを送る
# ==============================================================================
resource "aws_iam_role" "ecs_task_execution" {
  name = "${var.project_name}-${var.environment}-ecs-exec-role"

  # 信頼ポリシー：ECSのサービス基盤にこのロールを使わせる許可設定
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = format("%s.%s.%s", "ecs-tasks", "amazonaws", "com")
        }
      }
    ]
  })
}

# AWS公式の標準ポリシー（AmazonECSTaskExecutionRolePolicy）を上記ロールに紐付け
resource "aws_iam_role_policy_attachment" "ecs_task_execution_policy" {
  role       = aws_iam_role.ecs_task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}


# ==============================================================================
# 2. ECSタスクロール（Task Role）
#    役割：コンテナ内で動く「Pythonアプリケーション本体」がAWSサービスを使うための権限
#    用途：S3へのファイル保存・取得、BedrockでのAI推論、Pollyでの音声合成
#    ※アクセスキー（パスワード）をコードに書かずに安全に認証（キーレス認証）するために必須
# ==============================================================================
resource "aws_iam_role" "ecs_task" {
  name = "${var.project_name}-${var.environment}-ecs-task-role"

  # 信頼ポリシー：Pythonアプリが動くECSタスクにこのロールを引き受けさせる設定
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = format("%s.%s.%s", "ecs-tasks", "amazonaws", "com")
        }
      }
    ]
  })
}

# Pythonアプリケーションに許可する具体的な操作リスト（最小権限の原則）
resource "aws_iam_role_policy" "ecs_task_app_policy" {
  name = "${var.project_name}-${var.environment}-app-policy"
  role = aws_iam_role.ecs_task.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # 【S3バケット自体の操作】バケット内のファイル一覧を取得する権限（対象バケットのみに限定）
        Sid    = "S3BucketAccess"
        Effect = "Allow"
        Action = [
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.rag_storage.arn
        ]
      },
      {
        # 【S3内ファイルの操作】ドキュメント・画像・ベクトルデータの読み書き・削除権限（対象バケット配下のみに限定）
        Sid    = "S3ObjectAccess"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject"
        ]
        Resource = [
          "${aws_s3_bucket.rag_storage.arn}/*"
        ]
      },
      {
        # 【Amazon Bedrockの操作】Embedding（ベクトル化）とLLM（回答生成・ストリーミング）を呼び出す権限
        Sid    = "BedrockInvokeAccess"
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream"
        ]
        Resource = "*"
      },
      {
        # 【Amazon Pollyの操作】AIの回答テキストを日本語音声（MP3等）に変換する権限
        Sid    = "PollySynthesizeAccess"
        Effect = "Allow"
        Action = [
          "polly:SynthesizeSpeech"
        ]
        Resource = "*"
      }
    ]
  })
}
