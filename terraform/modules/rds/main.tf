resource "aws_db_subnet_group" "this" {
  name       = "${var.name_prefix}-db-subnet"
  subnet_ids = var.private_subnet_ids

  tags = {
    Name = "${var.name_prefix}-db-subnet"
  }
}

resource "aws_db_instance" "this" {
  identifier                   = "${var.name_prefix}-db"
  engine                       = "postgres"
  engine_version               = "15"
  instance_class               = var.db_instance_class
  allocated_storage            = 20
  max_allocated_storage        = 100
  storage_type                 = "gp3"
  db_name                      = var.db_name
  username                     = var.db_username
  password                     = var.db_password
  db_subnet_group_name         = aws_db_subnet_group.this.name
  vpc_security_group_ids       = [var.rds_security_group_id]
  publicly_accessible          = false
  multi_az                     = false
  backup_retention_period      = var.backup_retention_period
  deletion_protection          = false
  skip_final_snapshot          = true
  performance_insights_enabled = false

  tags = {
    Name = "${var.name_prefix}-db"
  }
}
