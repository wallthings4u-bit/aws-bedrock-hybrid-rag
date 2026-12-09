#Application Load Balancer・ターゲットグループ・リスナー
# Application Load Balancer
resource "aws_lb" "main" {
  name               = "${var.project_name}-${var.environment}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = aws_subnet.public[*].id
}

# ターゲットグループ(受け付けた通信の転送先（アプリ本体）をまとめたグループ)
#ECSコンテナ内の Streamlit が動いている 8501 番ポート
resource "aws_lb_target_group" "app" {
  name        = "${var.project_name}-${var.environment}-tg"
  port        = 8501
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  #30秒ごとのヘルスチェック
  health_check {
    path                = "/_stcore/health"
    protocol            = "HTTP"
    matcher             = "200"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }
}

# HTTPリスナー(外部からのアクセスを受け付ける入り口)
#ポート 80 番（HTTP） で外からのアクセスを待ち受けます

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  #アクセスが来たら、無条件でターゲットグループへ転送（forward）する
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }
}
