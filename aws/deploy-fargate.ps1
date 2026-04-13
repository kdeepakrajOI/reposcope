# AWS Fargate Deployment Script for RepoScope
# Two-container architecture: Next.js frontend + FastAPI backend
# Both containers run in the same Fargate task (share localhost)

param(
    [Parameter(Mandatory=$true)]
    [string]$AWSAccountId,
    
    [Parameter(Mandatory=$false)]
    [string]$AWSRegion = "us-east-1",
    
    [Parameter(Mandatory=$false)]
    [string]$ClusterName = "reposcope-cluster",
    
    [Parameter(Mandatory=$false)]
    [string]$ServiceName = "reposcope-service",
    
    [Parameter(Mandatory=$false)]
    [string]$GitHubToken = "",
    
    [Parameter(Mandatory=$false)]
    [string]$VpcId,
    
    [Parameter(Mandatory=$false)]
    [string]$SubnetIds,
    
    [Parameter(Mandatory=$false)]
    [string]$SecurityGroupId
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " RepoScope AWS Fargate Deployment" -ForegroundColor Cyan
Write-Host " Next.js Frontend + FastAPI Backend" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "Account : $AWSAccountId" -ForegroundColor Gray
Write-Host "Region  : $AWSRegion" -ForegroundColor Gray
Write-Host "Cluster : $ClusterName" -ForegroundColor Gray
Write-Host ""

# ── Step 1: Create ECR repositories ──────────────────────────────────────────
Write-Host "[1/9] Creating ECR repositories..." -ForegroundColor Yellow

foreach ($repo in @("reposcope-frontend", "reposcope-backend")) {
    aws ecr describe-repositories --repository-names $repo --region $AWSRegion 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        aws ecr create-repository --repository-name $repo --region $AWSRegion | Out-Null
        Write-Host "  ECR '$repo' created" -ForegroundColor Green
    } else {
        Write-Host "  ECR '$repo' already exists" -ForegroundColor Green
    }
}

# ── Step 2: Build and push Docker images ─────────────────────────────────────
Write-Host ""
Write-Host "[2/9] Building and pushing Docker images..." -ForegroundColor Yellow

$ECRBase = "$AWSAccountId.dkr.ecr.$AWSRegion.amazonaws.com"

# Login to ECR
aws ecr get-login-password --region $AWSRegion | docker login --username AWS --password-stdin $ECRBase

# Build backend (context = repo root, dockerfile = backend/Dockerfile)
Write-Host "  Building backend image..." -ForegroundColor Gray
Push-Location $RepoRoot
docker build -t reposcope-backend:latest -f backend/Dockerfile .
docker tag reposcope-backend:latest "$ECRBase/reposcope-backend:latest"
docker push "$ECRBase/reposcope-backend:latest"
Pop-Location
Write-Host "  Backend image pushed" -ForegroundColor Green

# Build frontend (context = frontend/, dockerfile = frontend/Dockerfile)
Write-Host "  Building frontend image..." -ForegroundColor Gray
Push-Location "$RepoRoot/frontend"
docker build -t reposcope-frontend:latest .
docker tag reposcope-frontend:latest "$ECRBase/reposcope-frontend:latest"
docker push "$ECRBase/reposcope-frontend:latest"
Pop-Location
Write-Host "  Frontend image pushed" -ForegroundColor Green

# ── Step 3: Create ECS cluster ───────────────────────────────────────────────
Write-Host ""
Write-Host "[3/9] Creating ECS cluster..." -ForegroundColor Yellow
try {
    $ClusterStatus = (aws ecs describe-clusters --clusters $ClusterName --region $AWSRegion --query "clusters[0].status" --output text 2>$null)
    if ($ClusterStatus -eq "ACTIVE") {
        Write-Host "  Cluster already active" -ForegroundColor Green
    } else {
        throw "inactive"
    }
} catch {
    aws ecs create-cluster --cluster-name $ClusterName --region $AWSRegion | Out-Null
    Write-Host "  Cluster created" -ForegroundColor Green
}

# ── Step 4: CloudWatch log group ─────────────────────────────────────────────
Write-Host ""
Write-Host "[4/9] Creating CloudWatch log group..." -ForegroundColor Yellow
try {
    aws logs create-log-group --log-group-name "/ecs/reposcope" --region $AWSRegion 2>$null
    Write-Host "  Log group created" -ForegroundColor Green
} catch {
    Write-Host "  Log group already exists" -ForegroundColor Green
}

# ── Step 5: Register task definition ─────────────────────────────────────────
Write-Host ""
Write-Host "[5/9] Registering ECS task definition..." -ForegroundColor Yellow

$TaskDefContent = Get-Content "$PSScriptRoot/fargate-task-definition.json" -Raw
$TaskDefContent = $TaskDefContent.Replace('${AWS_ACCOUNT_ID}', $AWSAccountId)
$TaskDefContent = $TaskDefContent.Replace('${AWS_REGION}', $AWSRegion)
$TaskDefContent = $TaskDefContent.Replace('${GITHUB_TOKEN}', $GitHubToken)
$TaskDefContent | Out-File -FilePath "$PSScriptRoot/fargate-task-definition-processed.json" -Encoding UTF8

aws ecs register-task-definition `
    --cli-input-json "file://$PSScriptRoot/fargate-task-definition-processed.json" `
    --region $AWSRegion | Out-Null
Write-Host "  Task definition registered (1 vCPU, 2 GB)" -ForegroundColor Green

# ── Step 6: Networking ───────────────────────────────────────────────────────
Write-Host ""
Write-Host "[6/9] Configuring networking..." -ForegroundColor Yellow

if (-not $VpcId) {
    $VpcId = (aws ec2 describe-vpcs --filters "Name=isDefault,Values=true" `
        --query "Vpcs[0].VpcId" --output text --region $AWSRegion)
    if (-not $VpcId -or $VpcId -eq "None") {
        # No default VPC — use first available
        $VpcId = (aws ec2 describe-vpcs --query "Vpcs[0].VpcId" --output text --region $AWSRegion)
    }
    Write-Host "  VPC: $VpcId" -ForegroundColor Gray
}

if (-not $SubnetIds) {
    # Prefer public subnets (name contains 'Public' or has MapPublicIpOnLaunch)
    $Subnets = aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VpcId" `
        --query "Subnets[?Tags[?Key=='Name' && contains(Value,'Public')]].SubnetId" `
        --output text --region $AWSRegion
    if (-not $Subnets -or $Subnets -eq "None") {
        # Fallback: all subnets
        $Subnets = aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VpcId" `
            --query "Subnets[*].SubnetId" --output text --region $AWSRegion
    }
    $SubnetIds = $Subnets -replace '\s+', ','
    Write-Host "  Subnets: $SubnetIds" -ForegroundColor Gray
}

if (-not $SecurityGroupId) {
    $ExistingSG = aws ec2 describe-security-groups `
        --filters "Name=group-name,Values=reposcope-sg" "Name=vpc-id,Values=$VpcId" `
        --query "SecurityGroups[0].GroupId" --output text --region $AWSRegion 2>$null

    if ($ExistingSG -and $ExistingSG -ne "None") {
        $SecurityGroupId = $ExistingSG
        Write-Host "  Existing SG: $SecurityGroupId" -ForegroundColor Gray
    } else {
        $SecurityGroupId = aws ec2 create-security-group `
            --group-name "reposcope-sg" `
            --description "RepoScope ECS - HTTP on 80 and 3000" `
            --vpc-id $VpcId `
            --query "GroupId" --output text --region $AWSRegion

        aws ec2 authorize-security-group-ingress --group-id $SecurityGroupId `
            --protocol tcp --port 80 --cidr 0.0.0.0/0 --region $AWSRegion | Out-Null
        aws ec2 authorize-security-group-ingress --group-id $SecurityGroupId `
            --protocol tcp --port 3000 --cidr 0.0.0.0/0 --region $AWSRegion | Out-Null

        Write-Host "  SG created: $SecurityGroupId" -ForegroundColor Green
    }
}

# ── Step 7: Application Load Balancer ────────────────────────────────────────
Write-Host ""
Write-Host "[7/9] Setting up ALB..." -ForegroundColor Yellow
$LBName = "reposcope-alb"
$SubnetList = $SubnetIds.Split(',')

# Check if ALB already exists
$LBArn = aws elbv2 describe-load-balancers --names $LBName `
    --query "LoadBalancers[0].LoadBalancerArn" --output text --region $AWSRegion 2>$null

if ($LASTEXITCODE -eq 0 -and $LBArn -and $LBArn -ne "None") {
    $LBDNS = aws elbv2 describe-load-balancers --load-balancer-arns $LBArn `
        --query "LoadBalancers[0].DNSName" --output text --region $AWSRegion
    Write-Host "  ALB exists: $LBDNS" -ForegroundColor Gray

    $TargetGroupArn = aws elbv2 describe-target-groups --names "reposcope-tg" `
        --query "TargetGroups[0].TargetGroupArn" --output text --region $AWSRegion 2>$null
} else {
    # Create ALB
    $LBArn = aws elbv2 create-load-balancer `
        --name $LBName --subnets $SubnetList `
        --security-groups $SecurityGroupId `
        --scheme internet-facing --type application `
        --query "LoadBalancers[0].LoadBalancerArn" --output text --region $AWSRegion

    # Create target group
    $TargetGroupArn = aws elbv2 create-target-group `
        --name "reposcope-tg" `
        --protocol HTTP --port 3000 `
        --vpc-id $VpcId --target-type ip `
        --health-check-path "/" `
        --health-check-interval-seconds 30 `
        --health-check-timeout-seconds 5 `
        --healthy-threshold-count 2 `
        --unhealthy-threshold-count 3 `
        --query "TargetGroups[0].TargetGroupArn" --output text --region $AWSRegion

    # Create listener
    aws elbv2 create-listener --load-balancer-arn $LBArn `
        --protocol HTTP --port 80 `
        --default-actions "Type=forward,TargetGroupArn=$TargetGroupArn" `
        --region $AWSRegion | Out-Null

    $LBDNS = aws elbv2 describe-load-balancers --load-balancer-arns $LBArn `
        --query "LoadBalancers[0].DNSName" --output text --region $AWSRegion
    Write-Host "  ALB created: $LBDNS" -ForegroundColor Green
}

# ── Step 8: ECS Service ──────────────────────────────────────────────────────
Write-Host ""
Write-Host "[8/9] Creating ECS service..." -ForegroundColor Yellow

$ServiceJson = @"
{
  "cluster": "$ClusterName",
  "serviceName": "$ServiceName",
  "taskDefinition": "reposcope",
  "loadBalancers": [
    {
      "targetGroupArn": "$TargetGroupArn",
      "containerName": "frontend",
      "containerPort": 3000
    }
  ],
  "desiredCount": 1,
  "launchType": "FARGATE",
  "platformVersion": "LATEST",
  "networkConfiguration": {
    "awsvpcConfiguration": {
      "subnets": ["$($SubnetList -join '","')"],
      "securityGroups": ["$SecurityGroupId"],
      "assignPublicIp": "ENABLED"
    }
  },
  "healthCheckGracePeriodSeconds": 90,
  "schedulingStrategy": "REPLICA"
}
"@

$ServiceJson | Out-File -FilePath "$PSScriptRoot/service-config.json" -Encoding UTF8

aws ecs create-service --cli-input-json "file://$PSScriptRoot/service-config.json" --region $AWSRegion 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Service exists, forcing new deployment..." -ForegroundColor Yellow
    aws ecs update-service --cluster $ClusterName --service $ServiceName `
        --task-definition reposcope --desired-count 1 `
        --force-new-deployment --region $AWSRegion | Out-Null
    Write-Host "  ECS service updated" -ForegroundColor Green
} else {
    Write-Host "  ECS service created" -ForegroundColor Green
}

# ── Step 9: Auto Scaling ─────────────────────────────────────────────────────
Write-Host ""
Write-Host "[9/9] Configuring auto scaling..." -ForegroundColor Yellow

aws application-autoscaling register-scalable-target `
    --service-namespace ecs `
    --resource-id "service/$ClusterName/$ServiceName" `
    --scalable-dimension ecs:service:DesiredCount `
    --min-capacity 0 --max-capacity 3 `
    --region $AWSRegion 2>$null

Write-Host "  Auto scaling: min=0, max=3" -ForegroundColor Green

# ── Summary ──────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "======================================================" -ForegroundColor Green
Write-Host " Deployment Complete!" -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  URL: http://$LBDNS" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Architecture:" -ForegroundColor Gray
Write-Host "    Internet -> ALB (:80) -> Frontend (:3000) -proxy-> Backend (:8000)" -ForegroundColor Gray
Write-Host "    Both containers share localhost in the same Fargate task" -ForegroundColor Gray
Write-Host ""
Write-Host "  Redeploy:  .\aws\deploy-fargate.ps1 -AWSAccountId $AWSAccountId" -ForegroundColor Gray
Write-Host "  Tear down: .\aws\teardown-fargate.ps1 -AWSAccountId $AWSAccountId" -ForegroundColor Gray
Write-Host "  Logs:      aws logs tail /ecs/reposcope --follow --region $AWSRegion" -ForegroundColor Gray
Write-Host ""
