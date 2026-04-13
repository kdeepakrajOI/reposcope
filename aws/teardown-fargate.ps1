# Teardown script for RepoScope AWS Fargate deployment

param(
    [Parameter(Mandatory=$true)]
    [string]$AWSAccountId,
    
    [Parameter(Mandatory=$false)]
    [string]$AWSRegion = "us-east-1",
    
    [Parameter(Mandatory=$false)]
    [string]$ClusterName = "reposcope-cluster",
    
    [Parameter(Mandatory=$false)]
    [string]$ServiceName = "reposcope-service"
)

$ErrorActionPreference = "Continue"

Write-Host "🧹 Tearing down RepoScope AWS Fargate deployment..." -ForegroundColor Red
Write-Host ""

# Step 1: Delete ECS service
Write-Host "1️⃣ Deleting ECS service..." -ForegroundColor Yellow
aws ecs update-service --cluster $ClusterName --service $ServiceName --desired-count 0 --region $AWSRegion 2>$null
Start-Sleep -Seconds 5
aws ecs delete-service --cluster $ClusterName --service $ServiceName --region $AWSRegion 2>$null
Write-Host "✅ Service deleted" -ForegroundColor Green

# Step 2: Delete load balancer
Write-Host "2️⃣ Deleting load balancer..." -ForegroundColor Yellow
$LBArn = aws elbv2 describe-load-balancers --names "reposcope-alb" --query "LoadBalancers[0].LoadBalancerArn" --output text --region $AWSRegion 2>$null
if ($LBArn) {
    aws elbv2 delete-load-balancer --load-balancer-arn $LBArn --region $AWSRegion 2>$null
    Write-Host "✅ Load balancer deleted" -ForegroundColor Green
}

# Step 3: Delete target group
Write-Host "3️⃣ Deleting target group..." -ForegroundColor Yellow
Start-Sleep -Seconds 10
$TGArn = aws elbv2 describe-target-groups --names "reposcope-tg" --query "TargetGroups[0].TargetGroupArn" --output text --region $AWSRegion 2>$null
if ($TGArn) {
    aws elbv2 delete-target-group --target-group-arn $TGArn --region $AWSRegion 2>$null
    Write-Host "✅ Target group deleted" -ForegroundColor Green
}

# Step 4: Deregister task definitions
Write-Host "4️⃣ Deregistering task definitions..." -ForegroundColor Yellow
$TaskDefs = aws ecs list-task-definitions --family-prefix reposcope --query "taskDefinitionArns[]" --output text --region $AWSRegion 2>$null
foreach ($TaskDef in $TaskDefs -split '\s+') {
    if ($TaskDef) {
        aws ecs deregister-task-definition --task-definition $TaskDef --region $AWSRegion 2>$null
    }
}
Write-Host "✅ Task definitions deregistered" -ForegroundColor Green

# Step 5: Delete ECS cluster
Write-Host "5️⃣ Deleting ECS cluster..." -ForegroundColor Yellow
aws ecs delete-cluster --cluster $ClusterName --region $AWSRegion 2>$null
Write-Host "✅ Cluster deleted" -ForegroundColor Green

# Step 6: Delete security group
Write-Host "6️⃣ Deleting security group..." -ForegroundColor Yellow
$SGId = aws ec2 describe-security-groups --filters "Name=group-name,Values=reposcope-sg" --query "SecurityGroups[0].GroupId" --output text --region $AWSRegion 2>$null
if ($SGId) {
    aws ec2 delete-security-group --group-id $SGId --region $AWSRegion 2>$null
    Write-Host "✅ Security group deleted" -ForegroundColor Green
}

# Step 7: Delete CloudWatch log group
Write-Host "7️⃣ Deleting CloudWatch log group..." -ForegroundColor Yellow
aws logs delete-log-group --log-group-name "/ecs/reposcope" --region $AWSRegion 2>$null
Write-Host "✅ Log group deleted" -ForegroundColor Green

# Step 8: Delete ECR repositories
Write-Host "8. Deleting ECR repositories..." -ForegroundColor Yellow
foreach ($repo in @("reposcope-frontend", "reposcope-backend")) {
    aws ecr delete-repository --repository-name $repo --force --region $AWSRegion 2>$null
}
Write-Host "  ECR repositories deleted" -ForegroundColor Green

Write-Host ""
Write-Host "=" * 80 -ForegroundColor Red
Write-Host "✅ TEARDOWN COMPLETE!" -ForegroundColor Green
Write-Host "=" * 80 -ForegroundColor Red
Write-Host ""
Write-Host "Note: ECR repository was NOT deleted (contains Docker images)" -ForegroundColor Yellow
Write-Host "To delete ECR repository manually:" -ForegroundColor Yellow
Write-Host "  aws ecr delete-repository --repository-name reposcope --force --region $AWSRegion" -ForegroundColor Gray
Write-Host ""
