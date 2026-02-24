variable "name_prefix" {
  type = string
}

variable "app_name" {
  type = string
}

variable "environment" {
  type = string
}

variable "region" {
  type = string
}

variable "container_port" {
  type = number
}

variable "container_cpu" {
  type = number
}

variable "container_memory" {
  type = number
}

variable "desired_count" {
  type = number
}

variable "ecr_repository_name" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "ecs_security_group_id" {
  type = string
}

variable "target_group_arn" {
  type = string
}

variable "execution_role_arn" {
  type = string
}

variable "task_role_arn" {
  type = string
}

variable "database_url_secret_arn" {
  type = string
}

variable "secret_key_secret_arn" {
  type = string
}

variable "s3_bucket_name" {
  type = string
}

variable "alb_dns_name" {
  type = string
}

variable "log_retention_days" {
  type = number
}
