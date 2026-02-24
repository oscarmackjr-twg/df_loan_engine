terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }

  # Uncomment and configure for remote state:
  # backend "s3" {
  #   bucket         = "loan-engine-terraform-state"
  #   key            = "test/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "loan-engine-terraform-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project     = var.app_name
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

locals {
  name_prefix = "${var.app_name}-${var.environment}"
}

resource "random_password" "db_password" {
  length           = 32
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

resource "random_password" "secret_key" {
  length  = 64
  special = false
}

module "networking" {
  source = "./modules/networking"

  name_prefix          = local.name_prefix
  vpc_cidr             = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  availability_zones   = var.availability_zones
  container_port       = var.container_port
}

module "rds" {
  source = "./modules/rds"

  name_prefix             = local.name_prefix
  db_name                 = var.db_name
  db_username             = var.db_username
  db_password             = random_password.db_password.result
  db_instance_class       = var.db_instance_class
  private_subnet_ids      = module.networking.private_subnet_ids
  rds_security_group_id   = module.networking.rds_security_group_id
  backup_retention_period = var.db_backup_retention_period
}

module "secrets" {
  source = "./modules/secrets"

  name_prefix = local.name_prefix
  db_username = var.db_username
  db_password = random_password.db_password.result
  db_name     = var.db_name
  db_endpoint = module.rds.db_endpoint
  db_port     = module.rds.db_port
  secret_key  = random_password.secret_key.result
}

module "s3" {
  source = "./modules/s3"

  name_prefix   = local.name_prefix
  force_destroy = var.s3_force_destroy
}

module "iam" {
  source = "./modules/iam"

  name_prefix   = local.name_prefix
  s3_bucket_arn = module.s3.bucket_arn
  secrets_arns  = module.secrets.secret_arns
}

module "alb" {
  source = "./modules/alb"

  name_prefix           = local.name_prefix
  vpc_id                = module.networking.vpc_id
  public_subnet_ids     = module.networking.public_subnet_ids
  alb_security_group_id = module.networking.alb_security_group_id
  container_port        = var.container_port
  health_check_path     = var.health_check_path
}

module "ecs" {
  source = "./modules/ecs"

  name_prefix             = local.name_prefix
  app_name                = var.app_name
  environment             = var.environment
  region                  = var.region
  container_port          = var.container_port
  container_cpu           = var.container_cpu
  container_memory        = var.container_memory
  desired_count           = var.desired_count
  ecr_repository_name     = var.app_name
  private_subnet_ids      = module.networking.private_subnet_ids
  ecs_security_group_id   = module.networking.ecs_security_group_id
  target_group_arn        = module.alb.target_group_arn
  execution_role_arn      = module.iam.execution_role_arn
  task_role_arn           = module.iam.task_role_arn
  database_url_secret_arn = module.secrets.database_url_secret_arn
  secret_key_secret_arn   = module.secrets.secret_key_secret_arn
  s3_bucket_name          = module.s3.bucket_name
  alb_dns_name            = module.alb.alb_dns_name
  log_retention_days      = var.log_retention_days
}
