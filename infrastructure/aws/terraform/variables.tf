variable "project_name" {
  type    = string
  default = "campus-fit"
}
variable "aws_region" {
  type    = string
  default = "ap-northeast-2"
}
variable "vpc_cidr" {
  type    = string
  default = "10.42.0.0/16"
}
variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}
variable "ec2_instance_type" {
  type    = string
  default = "t4g.small"
}
variable "bedrock_model_id" {
  type        = string
  description = "Bedrock Converse API를 지원하고 계정에서 활성화한 모델 또는 inference profile ID"
  default     = "amazon.nova-lite-v1:0"
}
variable "github_repository" {
  type    = string
  default = "nxtcloud-edu/2026-kusj-proj-team02"
}
