# AWS Fargate Deployment Guide (Scale-to-Zero)

Deploy RepoScope to AWS Fargate with Application Auto Scaling that scales down to **zero tasks** when idle.

## 💰 Cost Model

- **When idle**: $0/hour (scaled to 0 tasks)
- **When running**: ~$0.05/hour (1 vCPU, 1GB memory)
- **Typical monthly cost**: $2-5 for occasional use

## 🎯 Features

✅ **Scale to Zero** - No cost when not in use  
✅ **Auto Wake-up** - Starts automatically when accessed  
✅ **Application Load Balancer** - Stable URL endpoint  
✅ **CloudWatch Logging** - Full monitoring  
✅ **30-60 second cold start** - Acceptable for internal tools

---

## 📋 Prerequisites

1. **AWS CLI installed and configured**
   ```powershell
   aws --version
   aws configure  # Set your credentials
   ```

2. **Docker installed and running**
   ```powershell
   docker --version
   ```

3. **AWS Account with permissions for:**
   - ECR (Elastic Container Registry)
   - ECS (Elastic Container Service)
   - EC2 (for VPC/networking)
   - ELB (Elastic Load Balancing)
   - CloudWatch Logs
   - Application Auto Scaling
   - IAM (for roles)

4. **Required IAM Roles:**
   
   **ecsTaskExecutionRole** (for pulling images and logging):
   ```powershell
   aws iam create-role --role-name ecsTaskExecutionRole --assume-role-policy-document '{
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"Service": "ecs-tasks.amazonaws.com"},
       "Action": "sts:AssumeRole"
     }]
   }'
   
   aws iam attach-role-policy --role-name ecsTaskExecutionRole --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
   ```
   
   **ecsTaskRole** (for application permissions):
   ```powershell
   aws iam create-role --role-name ecsTaskRole --assume-role-policy-document '{
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"Service": "ecs-tasks.amazonaws.com"},
       "Action": "sts:AssumeRole"
     }]
   }'
   ```

---

## 🚀 Deployment Steps

### Step 1: Get your AWS Account ID and Region

```powershell
$AWSAccountId = aws sts get-caller-identity --query "Account" --output text
$AWSRegion = "us-east-1"  # Change to your preferred region

Write-Host "Account ID: $AWSAccountId"
Write-Host "Region: $AWSRegion"
```

### Step 2: Run the deployment script

```powershell
cd reposcope
.\aws\deploy-fargate.ps1 -AWSAccountId $AWSAccountId -AWSRegion $AWSRegion
```

The script will automatically:
1. ✅ Create ECR repository
2. ✅ Build and push Docker image
3. ✅ Create ECS cluster
4. ✅ Register task definition
5. ✅ Create Application Load Balancer
6. ✅ Create ECS service
7. ✅ Configure auto-scaling (min=0, max=3)

### Step 3: Wait for deployment (~5 minutes)

The script will output the load balancer URL:
```
🌐 Access your application at: http://reposcope-alb-1234567890.us-east-1.elb.amazonaws.com
```

### Step 4: Access RepoScope

Open the URL in your browser. **First access will take 30-60 seconds** (cold start from zero tasks).

---

## 📊 Monitoring

### Check service status:
```powershell
aws ecs describe-services --cluster reposcope-cluster --services reposcope-service --region $AWSRegion
```

### Check running tasks:
```powershell
aws ecs list-tasks --cluster reposcope-cluster --service-name reposcope-service --region $AWSRegion
```

### View logs:
```powershell
aws logs tail /ecs/reposcope --follow --region $AWSRegion
```

### Check auto-scaling status:
```powershell
aws application-autoscaling describe-scalable-targets `
  --service-namespace ecs `
  --resource-ids service/reposcope-cluster/reposcope-service `
  --region $AWSRegion
```

---

## ⚙️ How Scale-to-Zero Works

1. **Idle Detection**: When ALB receives zero requests for 5 minutes
2. **Scale Down**: Auto-scaling policy reduces desired count to 0
3. **Task Termination**: ECS stops the running task
4. **Cost**: $0/hour when at 0 tasks

5. **New Request**: User accesses the URL
6. **ALB Queues Request**: ALB waits for healthy target
7. **Auto Scale-Up**: Policy triggers and sets desired count to 1
8. **Task Start**: ECS starts a new task (~30-60s)
9. **Health Check**: Task becomes healthy
10. **Request Served**: User gets response

---

## 🔧 Configuration Options

### Custom VPC/Subnets:
```powershell
.\aws\deploy-fargate.ps1 `
  -AWSAccountId $AWSAccountId `
  -AWSRegion $AWSRegion `
  -VpcId "vpc-12345678" `
  -SubnetIds "subnet-111,subnet-222" `
  -SecurityGroupId "sg-123456"
```

### Adjust auto-scaling thresholds:
Edit `aws/deploy-fargate.ps1` line with `ScaleInCooldown`:
- `ScaleInCooldown: 300` = 5 minutes idle before scale-down
- `ScaleInCooldown: 600` = 10 minutes idle before scale-down

### Adjust task size (CPU/Memory):
Edit `aws/fargate-task-definition.json`:
```json
"cpu": "512",     // 0.5 vCPU (256, 512, 1024, 2048, 4096)
"memory": "1024"  // 1GB (512, 1024, 2048, 4096, 8192, 16384)
```

---

## 💸 Cost Breakdown

**Fargate Compute:**
- $0.04048/vCPU/hour × 0.5 vCPU = $0.02024/hour
- $0.004445/GB/hour × 1GB = $0.004445/hour
- **Total: ~$0.025/hour when running**

**Application Load Balancer:**
- $0.0225/hour = ~$16.20/month (fixed cost)
- $0.008/LCU-hour (minimal for low traffic)

**CloudWatch Logs:**
- First 5GB free
- Negligible for internal tools

**Example monthly costs:**
- **Always idle**: ~$16/month (ALB only)
- **2 hours/day usage**: ~$18/month
- **8 hours/day usage**: ~$22/month

---

## 🛑 Teardown (Delete Everything)

To remove all AWS resources:

```powershell
.\aws\teardown-fargate.ps1 -AWSAccountId $AWSAccountId -AWSRegion $AWSRegion
```

This deletes:
- ECS service and cluster
- Load balancer and target group
- Security group
- CloudWatch log group
- Task definitions

**Note**: ECR repository (Docker images) is preserved. To delete:
```powershell
aws ecr delete-repository --repository-name reposcope --force --region $AWSRegion
```

---

## 🐛 Troubleshooting

### Tasks won't start:
```powershell
# Check task failures
aws ecs list-tasks --cluster reposcope-cluster --desired-status STOPPED --region $AWSRegion

# Get task details
aws ecs describe-tasks --cluster reposcope-cluster --tasks <task-arn> --region $AWSRegion
```

### Health check failing:
```powershell
# Check container logs
aws logs tail /ecs/reposcope --follow --region $AWSRegion
```

### Auto-scaling not working:
```powershell
# Verify scaling policies
aws application-autoscaling describe-scaling-policies `
  --service-namespace ecs `
  --resource-id service/reposcope-cluster/reposcope-service `
  --region $AWSRegion
```

### Load balancer not accessible:
```powershell
# Check security group rules
aws ec2 describe-security-groups --filters "Name=group-name,Values=reposcope-sg" --region $AWSRegion

# Ensure port 80 is open
aws ec2 authorize-security-group-ingress `
  --group-id <sg-id> `
  --protocol tcp `
  --port 80 `
  --cidr 0.0.0.0/0 `
  --region $AWSRegion
```

---

## 🔒 Security Considerations

1. **Public Access**: By default, the ALB is internet-facing
   - To make it internal: Change `--scheme` to `internal` in deploy script
   
2. **HTTPS**: Add AWS Certificate Manager certificate
   ```powershell
   # Create HTTPS listener
   aws elbv2 create-listener `
     --load-balancer-arn <lb-arn> `
     --protocol HTTPS `
     --port 443 `
     --certificates CertificateArn=<cert-arn> `
     --default-actions Type=forward,TargetGroupArn=<tg-arn>
   ```

3. **Authentication**: Add Cognito or ALB authentication rules

4. **Network Isolation**: Use private subnets with NAT Gateway

---

## 📚 Next Steps

- Set up custom domain (Route 53)
- Enable HTTPS with ACM certificate
- Configure CloudWatch alarms
- Add GitHub OAuth for private repos
- Integrate with CI/CD pipeline

---

## 🆘 Support

For issues or questions:
1. Check CloudWatch logs first
2. Review AWS ECS console for service status
3. Verify IAM role permissions
4. Check security group rules

**Common fixes:**
- Redeploy: `.\aws\deploy-fargate.ps1` (idempotent)
- Force new deployment: `aws ecs update-service --cluster reposcope-cluster --service reposcope-service --force-new-deployment --region $AWSRegion`
