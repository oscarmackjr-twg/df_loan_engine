param(
  [string]$Environment = "test",
  [string]$Region = "us-east-1",
  [string]$AppName = "loan-engine",
  [switch]$SkipBuild,
  [switch]$SkipPush
)

$ErrorActionPreference = "Stop"

$Cluster = "$AppName-$Environment"
$Service = "$AppName-$Environment"
$Repo = $AppName

$AccountId = aws sts get-caller-identity --query Account --output text
$Registry = "$AccountId.dkr.ecr.$Region.amazonaws.com"
$ImageTag = Get-Date -Format "yyyyMMdd-HHmmss"
$ImageUri = "$Registry/${Repo}:$ImageTag"

Write-Host "=== Loan Engine Manual Deployment ===" -ForegroundColor Cyan
Write-Host "Cluster: $Cluster"
Write-Host "Service: $Service"
Write-Host "Image:   $ImageUri"

if (-not $SkipBuild) {
  Write-Host "`n[1/4] Building image..." -ForegroundColor Yellow
  docker build -f deploy/Dockerfile -t $ImageUri -t "$Registry/${Repo}:latest" .
}

if (-not $SkipPush) {
  Write-Host "`n[2/4] Pushing image..." -ForegroundColor Yellow
  aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin $Registry
  docker push $ImageUri
  docker push "$Registry/${Repo}:latest"
}

Write-Host "`n[3/4] Triggering ECS deployment..." -ForegroundColor Yellow
aws ecs update-service --cluster $Cluster --service $Service --force-new-deployment | Out-Null

Write-Host "`n[4/4] Waiting for ECS service stabilization..." -ForegroundColor Yellow
aws ecs wait services-stable --cluster $Cluster --services $Service

$AlbDns = aws elbv2 describe-load-balancers --names "$Cluster-alb" --query 'LoadBalancers[0].DNSName' --output text 2>$null
if ($AlbDns) {
  Write-Host "Application URL: http://$AlbDns" -ForegroundColor Green
}
