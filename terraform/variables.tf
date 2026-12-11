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

variable "app_user_id" {
  description = "一般利用者（社内社員）のログインID"
  type        = string
  default     = "staff01"
}

variable "app_password" {
  description = "一般利用者（社内社員）のログインパスワード"
  type        = string
  sensitive   = true
}

variable "admin_user_id" {
  description = "管理者（ナレッジ登録担当）のログインID"
  type        = string
  default     = "admin01"
}

variable "admin_password" {
  description = "管理者（ナレッジ登録担当）のログインパスワード"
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
