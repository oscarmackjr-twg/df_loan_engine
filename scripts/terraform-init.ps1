param(
  [string]$Environment = "test",
  [string]$Region = "us-east-1",
  [switch]$CreateStateBackend
)

$ErrorActionPreference = "Stop"

Write-Host "=== Loan Engine Terraform Setup ===" -ForegroundColor Cyan

if (-not (Get-Command terraform -ErrorAction SilentlyContinue)) {
  Write-Host "ERROR: Terraform is not installed." -ForegroundColor Red
  exit 1
}

terraform --version

Write-Host "`nVerifying AWS credentials..." -ForegroundColor Yellow
aws sts get-caller-identity | Out-Null
if ($LASTEXITCODE -ne 0) {
  Write-Host "ERROR: AWS credentials are not configured." -ForegroundColor Red
  exit 1
}

if ($CreateStateBackend) {
  $StateBucket = "loan-engine-terraform-state"
  $LockTable = "loan-engine-terraform-locks"

  Write-Host "`nCreating state backend resources..." -ForegroundColor Yellow
  aws s3api create-bucket --bucket $StateBucket --region $Region 2>$null | Out-Null
  aws s3api put-bucket-versioning --bucket $StateBucket --versioning-configuration Status=Enabled | Out-Null
  aws s3api put-public-access-block --bucket $StateBucket --public-access-block-configuration '{"BlockPublicAcls":true,"IgnorePublicAcls":true,"BlockPublicPolicy":true,"RestrictPublicBuckets":true}' | Out-Null

  aws dynamodb create-table --table-name $LockTable --region $Region `
    --attribute-definitions AttributeName=LockID,AttributeType=S `
    --key-schema AttributeName=LockID,KeyType=HASH `
    --billing-mode PAY_PER_REQUEST 2>$null | Out-Null

  Write-Host "State bucket: $StateBucket" -ForegroundColor Green
  Write-Host "Lock table:   $LockTable" -ForegroundColor Green
}

Push-Location terraform
terraform init
Pop-Location

Write-Host "`nSetup complete." -ForegroundColor Green
Write-Host "Next: terraform -chdir=terraform plan -var-file=terraform.tfvars"
