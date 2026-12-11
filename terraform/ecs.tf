#ECSクラスター・タスク定義・サービス・CloudWatch Logs
# ==============================================================================
# 1. CloudWatch Logs（ログの保存先）
#    Lambdaでいう「/aws/lambda/関数名」のロググループと同じ役割です。
#    Pythonの print() やエラーログはすべてここに自動転送されます。
# ==============================================================================
resource "aws_cloudwatch_log_group" "ecs" {
  name              = "/ecs/${var.project_name}-${var.environment}"
  retention_in_days = 7 # ログの保存期間（7日後に自動削除して課金を抑制）
}

# ==============================================================================
# 2. ECS クラスター（コンテナを動かすための「土台・箱」）
#    サーバーレスな「Fargate」を使うため、裏側のEC2サーバー管理は一切不要です。
#    ※箱を作るだけなら料金は0円です。
# ==============================================================================
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-${var.environment}-cluster"
}

# ==============================================================================
# 3. ECS タスク定義（コンテナの「設計図」）
#    Lambdaでいう「ランタイム・メモリ・環境変数の設定画面」にあたります。
#    どのDockerイメージを、どれくらいのスペックと環境変数で動かすかを定義します。
# ==============================================================================
resource "aws_ecs_task_definition" "app" {
  family                   = "${var.project_name}-${var.environment}-task"
  network_mode             = "awsvpc"       # Fargateでは「awsvpc」の指定が必須
  requires_compatibilities = ["FARGATE"]    # サーバー管理不要なFargateを指定
  cpu                      = var.ecs_cpu    # 割り当てるCPU（512 = 0.5 vCPU）
  memory                   = var.ecs_memory # 割り当てるメモリ（1024 = 1 GB）
  # AWS基盤がイメージ取得・ログ出力に使う権限
  execution_role_arn = aws_iam_role.ecs_task_execution.arn
  # PythonコードがS3・Bedrock・Pollyを叩く権限
  task_role_arn = aws_iam_role.ecs_task.arn

  # コンテナ内部の詳細設定
  container_definitions = jsonencode([
    {
      name = "streamlit-app"
      # ECRにプッシュしたDockerイメージを指定
      image = "${aws_ecr_repository.app.repository_url}:latest"
      # このコンテナが落ちたらタスク全体を再起動する設定
      essential = true

      # コンテナ内で待ち受けるポート番号（Streamlitの標準ポート8501番を開放）
      portMappings = [
        {
          containerPort = 8501
          hostPort      = 8501
          protocol      = "tcp"
        }
      ]

      # コンテナ内のPythonアプリに渡す環境変数（os.environ で読み込める値）
      environment = [
        {
          name  = "AWS_REGION"
          value = var.aws_region
        },
        {
          name  = "S3_BUCKET_NAME"
          value = aws_s3_bucket.rag_storage.id
        },
        {
          name  = "APP_USER_ID"
          value = var.app_user_id
        },
        {
          name  = "APP_PASSWORD"
          value = var.app_password
        },
        {
          name  = "ADMIN_USER_ID"
          value = var.admin_user_id
        },
        {
          name  = "ADMIN_PASSWORD"
          value = var.admin_password
        }
      ]

      # コンテナの標準出力（printやエラー）をCloudWatch Logsへ送る設定
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# ==============================================================================
# 4. ECS サービス（コンテナの「常駐・監視マネージャー」）
#    Lambda（リクエスト時だけ起動）と違い、Webアプリを常時待機させる仕組みです。
#    「常に1台（desired_count）を起動し続け、異常で落ちたら自動で作り直す」役目を持ちます。
# ==============================================================================
resource "aws_ecs_service" "app" {
  name            = "${var.project_name}-${var.environment}-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  # 起動しておくコンテナ数（コスト停止したい時は0にする）
  desired_count = var.ecs_desired_count
  launch_type   = "FARGATE"

  # コンテナを配置するネットワーク設定
  network_configuration {
    # パブリックサブネットに配置
    subnets = aws_subnet.public[*].id
    # ALBからのアクセスのみ許可するファイアウォール
    security_groups = [aws_security_group.ecs_tasks.id]
    # NAT GatewayなしでECR/Bedrockと通信するためパブリックIPを付与
    assign_public_ip = true
  }

  # ロードバランサー（ALB）との紐付け設定
  load_balancer {
    # ALBの転送先グループと接続
    target_group_arn = aws_lb_target_group.app.arn
    # 上記タスク定義のコンテナ名と一致させる
    container_name = "streamlit-app"
    # コンテナ側の8501番ポートへ通信を流す
    container_port = 8501
  }

  # ALBリスナーとECRイメージプッシュの両方が完了してからECSサービスを起動する
  depends_on = [
    aws_lb_listener.http,
    null_resource.docker_build_and_push
  ]
}
