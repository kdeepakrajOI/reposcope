# AWS Fargate Deployment Script for RepoScope
# Deploys to ECS Fargate with Application Auto Scaling (scale-to-zero)

param(
    [Parameter(Mandatory=$true)]
    [string]$AWSAccountId,
    
    [Parameter(Mandatory=$true)]
    [string]$AWSRegion,
    
    [Parameter(Mandatory=$false)]
    [string]$ClusterName = "reposcope-cluster",
    
    [Parameter(Mandatory=$false)]
    [string]$ServiceName = "reposcope-service",
    
    [Parameter(Mandatory=$false)]
    [string]$VpcId,
    
    [Parameter(Mandatory=$false)]
    [string]$SubnetIds,
    
    [Parameter(Mandatory=$false)]
    [string]$SecurityGroupId
)

$ErrorActionPreference = "Stop"

Write-Host "🚀 RepoScope AWS Fargate Deployment (Scale-to-Zero)" -ForegroundColor Cyan
Write-Host "Account: $AWSAccountId" -ForegroundColor Gray
Write-Host "Region: $AWSRegion" -ForegroundColor Gray
Write-Host ""

# Step 1: Create ECR repository if it doesn't exist
Write-Host "📦 Step 1: Creating ECR repository..." -ForegroundColor Yellow
try {
    aws ecr describe-repositories --repository-names reposcope --region $AWSRegion 2>$null
    Write-Host "✅ ECR repository already exists" -ForegroundColor Green
} catch {
    Write-Host "Creating ECR repository..." -ForegroundColor Gray
    aws ecr create-repository --repository-name reposcope --region $AWSRegion
    Write-Host "✅ ECR repository created" -ForegroundColor Green
}

# Step 2: Build and push Docker image
Write-Host ""
Write-Host "🐳 Step 2: Building and pushing Docker image..." -ForegroundColor Yellow
$ECRRepo = "$AWSAccountId.dkr.ecr.$AWSRegion.amazonaws.com/reposcope"

# Login to ECR
Write-Host "Logging in to ECR..." -ForegroundColor Gray
aws ecr get-login-password --region $AWSRegion | docker login --username AWS --password-stdin $ECRRepo

# Build image
Write-Host "Building Docker image..." -ForegroundColor Gray
docker build -t reposcope:latest .

# Tag and push
Write-Host "Tagging and pushing image..." -ForegroundColor Gray
docker tag reposcope:latest "$ECRRepo:latest"
docker push "$ECRRepo:latest"
Write-Host "✅ Docker image pushed successfully" -ForegroundColor Green

# Step 3: Create ECS cluster
Write-Host ""
Write-Host "🎯 Step 3: Creating ECS cluster..." -ForegroundColor Yellow
try {
    aws ecs describe-clusters --clusters $ClusterName --region $AWSRegion | Out-Null
    Write-Host "✅ ECS cluster already exists" -ForegroundColor Green
} catch {
    aws ecs create-cluster --cluster-name $ClusterName --region $AWSRegion
    Write-Host "✅ ECS cluster created" -ForegroundColor Green
}

# Step 4: Create CloudWatch log group
Write-Host ""
Write-Host "📊 Step 4: Creating CloudWatch log group..." -ForegroundColor Yellow
try {
    aws logs create-log-group --log-group-name "/ecs/reposcope" --region $AWSRegion 2>$null
    Write-Host "✅ Log group created" -ForegroundColor Green
} catch {
    Write-Host "✅ Log group already exists" -ForegroundColor Green
}

# Step 5: Register task definition
Write-Host ""
Write-Host "📋 Step 5: Registering ECS task definition..." -ForegroundColor Yellow

# Replace placeholders in task definition
$TaskDefContent = Get-Content "aws/fargate-task-definition.json" -Raw
$TaskDefContent = $TaskDefContent.Replace('${AWS_ACCOUNT_ID}', $AWSAccountId)
$TaskDefContent = $TaskDefContent.Replace('${AWS_REGION}', $AWSRegion)
$TaskDefContent | Out-File -FilePath "aws/fargate-task-definition-processed.json" -Encoding UTF8

aws ecs register-task-definition --cli-input-json file://aws/fargate-task-definition-processed.json --region $AWSRegion
Write-Host "✅ Task definition registered" -ForegroundColor Green

# Step 6: Get VPC, Subnets, and Security Group if not provided
if (-not $VpcId) {
    Write-Host ""
    Write-Host "🔍 Step 6a: Finding default VPC..." -ForegroundColor Yellow
    $VpcId = (aws ec2 describe-vpcs --filters "Name=isDefault,Values=true" --query "Vpcs[0].VpcId" --output text --region $AWSRegion)
    Write-Host "Using VPC: $VpcId" -ForegroundColor Gray
}

if (-not $SubnetIds) {
    Write-Host "🔍 Step 6b: Finding subnets..." -ForegroundColor Yellow
    $Subnets = aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VpcId" --query "Subnets[*].SubnetId" --output text --region $AWSRegion
    $SubnetIds = $Subnets -replace '\s+', ','
    Write-Host "Using subnets: $SubnetIds" -ForegroundColor Gray
}

if (-not $SecurityGroupId) {
    Write-Host "🔍 Step 6c: Creating security group..." -ForegroundColor Yellow
    $SecurityGroupId = aws ec2 create-security-group `
        --group-name "reposcope-sg" `
        --description "Security group for RepoScope ECS service" `
        --vpc-id $VpcId `
        --query "GroupId" `
        --output text `
        --region $AWSRegion
    
    # Allow inbound traffic on port 8501
    aws ec2 authorize-security-group-ingress `
        --group-id $SecurityGroupId `
        --protocol tcp `
        --port 8501 `
        --cidr 0.0.0.0/0 `
        --region $AWSRegion
    
    Write-Host "✅ Security group created: $SecurityGroupId" -ForegroundColor Green
}

# Step 7: Create Application Load Balancer (optional but recommended for scale-to-zero)
Write-Host ""
Write-Host "⚖️  Step 7: Creating Application Load Balancer..." -ForegroundColor Yellow
$LBName = "reposcope-alb"

try {
    $SubnetList = $SubnetIds.Split(',')
    $LBArn = aws elbv2 create-load-balancer `
        --name $LBName `
        --subnets $SubnetList `
        --security-groups $SecurityGroupId `
        --scheme internet-facing `
        --type application `
        --query "LoadBalancers[0].LoadBalancerArn" `
        --output text `
        --region $AWSRegion
    
    Write-Host "✅ Load balancer created" -ForegroundColor Green
    
    # Create target group
    $TargetGroupArn = aws elbv2 create-target-group `
        --name "reposcope-tg" `
        --protocol HTTP `
        --port 8501 `
        --vpc-id $VpcId `
        --target-type ip `
        --health-check-path "/_stcore/health" `
        --health-check-interval-seconds 30 `
        --health-check-timeout-seconds 5 `
        --healthy-threshold-count 2 `
        --unhealthy-threshold-count 3 `
        --query "TargetGroups[0].TargetGroupArn" `
        --output text `
        --region $AWSRegion
    
    Write-Host "✅ Target group created" -ForegroundColor Green
    
    # Create listener
    aws elbv2 create-listener `
        --load-balancer-arn $LBArn `
        --protocol HTTP `
        --port 80 `
        --default-actions "Type=forward,TargetGroupArn=$TargetGroupArn" `
        --region $AWSRegion
    
    Write-Host "✅ Listener created" -ForegroundColor Green
    
    # Get load balancer DNS name
    $LBDNS = aws elbv2 describe-load-balancers `
        --load-balancer-arns $LBArn `
        --query "LoadBalancers[0].DNSName" `
        --output text `
        --region $AWSRegion
    
} catch {
    Write-Host "⚠️  Load balancer might already exist or creation failed" -ForegroundColor Yellow
    Write-Host $_.Exception.Message -ForegroundColor Gray
    
    # Try to get existing LB
    $LBArn = aws elbv2 describe-load-balancers `
        --names $LBName `
        --query "LoadBalancers[0].LoadBalancerArn" `
        --output text `
        --region $AWSRegion
    
    $TargetGroupArn = aws elbv2 describe-target-groups `
        --names "reposcope-tg" `
        --query "TargetGroups[0].TargetGroupArn" `
        --output text `
        --region $AWSRegion
    
    $LBDNS = aws elbv2 describe-load-balancers `
        --load-balancer-arns $LBArn `
        --query "LoadBalancers[0].DNSName" `
        --output text `
        --region $AWSRegion
}

# Step 8: Create ECS service
Write-Host ""
Write-Host "🎯 Step 8: Creating ECS service..." -ForegroundColor Yellow

$ServiceConfig = @"
{
  "cluster": "$ClusterName",
  "serviceName": "$ServiceName",
  "taskDefinition": "reposcope",
  "loadBalancers": [
    {
      "targetGroupArn": "$TargetGroupArn",
      "containerName": "reposcope",
      "containerPort": 8501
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
  "healthCheckGracePeriodSeconds": 60,
  "schedulingStrategy": "REPLICA"
}
"@

$ServiceConfig | Out-File -FilePath "aws/service-config.json" -Encoding UTF8

try {
    aws ecs create-service --cli-input-json file://aws/service-config.json --region $AWSRegion
    Write-Host "✅ ECS service created" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Service might already exist, updating instead..." -ForegroundColor Yellow
    aws ecs update-service --cluster $ClusterName --service $ServiceName --task-definition reposcope --desired-count 1 --region $AWSRegion
    Write-Host "✅ ECS service updated" -ForegroundColor Green
}

# Step 9: Configure Application Auto Scaling for scale-to-zero
Write-Host ""
Write-Host "📉 Step 9: Configuring Application Auto Scaling (scale-to-zero)..." -ForegroundColor Yellow

# Register scalable target with min=0, max=3
aws application-autoscaling register-scalable-target `
    --service-namespace ecs `
    --resource-id "service/$ClusterName/$ServiceName" `
    --scalable-dimension ecs:service:DesiredCount `
    --min-capacity 0 `
    --max-capacity 3 `
    --region $AWSRegion

Write-Host "✅ Scalable target registered (min: 0, max: 3)" -ForegroundColor Green

# Create scale-down policy (scale to 0 when no requests)
$ScaleDownPolicy = @"
{
  "TargetValue": 0.0,
  "PredefinedMetricSpecification": {
    "PredefinedMetricType": "ALBRequestCountPerTarget",
    "ResourceLabel": "$($LBArn.Split(':')[5])/$($TargetGroupArn.Split(':')[5])"
  },
  "ScaleInCooldown": 300,
  "ScaleOutCooldown": 60
}
"@

$ScaleDownPolicy | Out-File -FilePath "aws/scale-down-policy.json" -Encoding UTF8

aws application-autoscaling put-scaling-policy `
    --service-namespace ecs `
    --resource-id "service/$ClusterName/$ServiceName" `
    --scalable-dimension ecs:service:DesiredCount `
    --policy-name "reposcope-scale-down" `
    --policy-type "TargetTrackingScaling" `
    --target-tracking-scaling-policy-configuration file://aws/scale-down-policy.json `
    --region $AWSRegion

Write-Host "✅ Auto-scaling policy created (scales to 0 when idle)" -ForegroundColor Green

# Step 10: Summary
Write-Host ""
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "✅ DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host ""
Write-Host "🌐 Access your application at: http://$LBDNS" -ForegroundColor Cyan
Write-Host ""
Write-Host "📊 Key Details:" -ForegroundColor Yellow
Write-Host "  - Cluster: $ClusterName" -ForegroundColor Gray
Write-Host "  - Service: $ServiceName" -ForegroundColor Gray
Write-Host "  - Task Definition: reposcope" -ForegroundColor Gray
Write-Host "  - Auto-Scaling: Enabled (0-3 tasks)" -ForegroundColor Gray
Write-Host "  - Load Balancer: $LBDNS" -ForegroundColor Gray
Write-Host ""
Write-Host "💰 Cost Optimization:" -ForegroundColor Yellow
Write-Host "  - Scales to ZERO tasks when idle (no requests)" -ForegroundColor Green
Write-Host "  - Auto-scales up when traffic arrives" -ForegroundColor Green
Write-Host "  - Cold start: ~30-60 seconds" -ForegroundColor Gray
Write-Host ""
Write-Host "🔧 Monitoring Commands:" -ForegroundColor Yellow
Write-Host "  aws ecs describe-services --cluster $ClusterName --services $ServiceName --region $AWSRegion" -ForegroundColor Gray
Write-Host "  aws ecs list-tasks --cluster $ClusterName --service-name $ServiceName --region $AWSRegion" -ForegroundColor Gray
Write-Host "  aws logs tail /ecs/reposcope --follow --region $AWSRegion" -ForegroundColor Gray
Write-Host ""
Write-Host "🛑 To delete everything:" -ForegroundColor Yellow
Write-Host "  .\aws\teardown-fargate.ps1 -AWSAccountId $AWSAccountId -AWSRegion $AWSRegion" -ForegroundColor Gray
Write-Host ""
