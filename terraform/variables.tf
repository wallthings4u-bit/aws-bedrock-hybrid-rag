#変数定義
variable "aws_region" {
  description = "AWSリージョン"
  type        = string
  default     = "ap-northeast-1"
}

variable "project_name" {
  description = "プロジェクト名（リソース名のプレフィックスに使用）"
  type        = string
  default     = "aws-bedrock-hybrid-rag"
}

variable "environment" {
  description = "環境名（dev / stg / prod）"
  type        = string
  default     = "prod"
}

variable "app_password" {
  description = "Webアプリケーションのログインパスワード"
  type        = string
  sensitive   = true
}

variable "ecs_desired_count" {
  description = "ECSサービスの起動タスク数（コスト停止時は0を指定）"
  type        = number
  default     = 1
}

variable "ecs_cpu" {
  description = "ECSタスクに割り当てるCPUユニット（1024 = 1 vCPU）"
  type        = number
  default     = 512
}

variable "ecs_memory" {
  description = "ECSタスクに割り当てるメモリ（MiB）"
  type        = number
  default     = 1024
}
