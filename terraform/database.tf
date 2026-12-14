resource "random_password" "db" {
  length  = 24
  special = false
}

resource "aws_db_subnet_group" "main" {
  name       = "${var.project}-db"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier             = "${var.project}-db"
  engine                 = "postgres"
  engine_version         = "16"
  instance_class         = "db.t3.micro" # free-tier eligible
  allocated_storage      = 20
  db_name                = "taskflow"
  username               = "taskflow"
  password               = random_password.db.result
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false
  skip_final_snapshot    = true # demo project; set false for real data
  storage_encrypted      = true
}

# The app reads DATABASE_URL from SSM Parameter Store, so the password never sits in the task definition.
resource "aws_ssm_parameter" "database_url" {
  name  = "/${var.project}/database_url"
  type  = "SecureString"
  value = "postgresql+psycopg2://taskflow:${random_password.db.result}@${aws_db_instance.main.address}:5432/taskflow"
}
