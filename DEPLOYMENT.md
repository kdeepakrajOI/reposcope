# 🚀 RepoScope Deployment Guide

## Deployment Options for OneIdentity Organization

This guide covers multiple ways to deploy RepoScope so everyone in your organization can access it.

---

## ⭐ **Recommended: AWS App Runner (Easiest AWS Option)**

AWS App Runner is the simplest way to deploy containerized web applications on AWS.

### Cost
- ~$5-20/month depending on usage
- Pay only when the app is running
- Scales automatically

### Steps

#### 1. Create Dockerfile
Already created (see below)

#### 2. Deploy to AWS App Runner

**Option A: Via AWS Console**
1. Go to **AWS App Runner** console
2. Click **Create service**
3. Choose **Source**: Container registry or Source code repository
4. If using GitHub:
   - Connect your GitHub account
   - Select the `reposcope` repository
   - Specify branch: `main`
5. Configure:
   - **Port**: 8501
   - **Build command**: (Auto-detected from Dockerfile)
   - **Start command**: `streamlit run app.py --server.port 8501 --server.address 0.0.0.0`
6. Set **Environment variables** (optional):
   - `GITHUB_TOKEN` for GitHub scanning
7. Review and **Create**

**Option B: Via AWS CLI**
```bash
# Install AWS CLI if needed
pip install awscli

# Configure credentials
aws configure

# Create App Runner service
aws apprunner create-service \
  --service-name reposcope \
  --source-configuration '{
    "CodeRepository": {
      "RepositoryUrl": "https://github.com/your-org/reposcope",
      "SourceCodeVersion": {
        "Type": "BRANCH",
        "Value": "main"
      },
      "CodeConfiguration": {
        "ConfigurationSource": "API",
        "CodeConfigurationValues": {
          "Runtime": "PYTHON_3",
          "BuildCommand": "pip install -r requirements.txt",
          "StartCommand": "streamlit run app.py --server.port 8501 --server.address 0.0.0.0",
          "Port": "8501"
        }
      }
    }
  }' \
  --instance-configuration '{
    "Cpu": "1 vCPU",
    "Memory": "2 GB"
  }'
```

#### 3. Access Your App
AWS will provide a URL like: `https://your-app.us-east-1.awsapprunner.com`

### Pros
- ✅ Easiest AWS deployment
- ✅ Automatic scaling
- ✅ HTTPS included
- ✅ No server management
- ✅ Pay-per-use pricing

### Cons
- ❌ Less control than EC2
- ❌ Cold starts if idle

---

## 🐳 **Option 2: AWS ECS Fargate (Production-Grade)**

For enterprise-grade deployment with more control.

### Cost
- ~$20-50/month for basic setup
- More expensive but highly scalable

### Steps

1. **Build and push Docker image**
```bash
# Build image
docker build -t reposcope:latest .

# Tag for ECR
docker tag reposcope:latest YOUR_AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/reposcope:latest

# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com

# Push to ECR
docker push YOUR_AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/reposcope:latest
```

2. **Create ECS Task Definition**
```json
{
  "family": "reposcope",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "reposcope",
      "image": "YOUR_AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/reposcope:latest",
      "portMappings": [
        {
          "containerPort": 8501,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "GITHUB_TOKEN",
          "value": "your_token_here"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/reposcope",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

3. **Create ECS Service with Load Balancer**
4. **Configure Application Load Balancer**
5. **Set up Route53 DNS** (optional): `reposcope.oneidentity.com`

### Pros
- ✅ Enterprise-grade
- ✅ High availability
- ✅ Auto-scaling
- ✅ Full control
- ✅ VPC integration

### Cons
- ❌ More complex setup
- ❌ Higher cost
- ❌ Requires more AWS knowledge

---

## 💻 **Option 3: AWS EC2 (Traditional)**

Run on a virtual machine - similar to SPP/SPS deployment.

### Cost
- ~$10-30/month (t3.small or t3.medium)

### Steps

1. **Launch EC2 Instance**
   - AMI: Ubuntu 22.04 LTS
   - Instance Type: t3.small (2 vCPU, 2 GB RAM)
   - Security Group: Allow port 8501 (or 80/443 with nginx)

2. **SSH into instance**
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

3. **Install dependencies**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python
sudo apt install python3 python3-pip git -y

# Clone repository
git clone https://github.com/your-org/reposcope.git
cd reposcope

# Install requirements
pip3 install -r requirements.txt
```

4. **Create systemd service**
```bash
sudo nano /etc/systemd/system/reposcope.service
```

Add:
```ini
[Unit]
Description=RepoScope Web Application
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/reposcope
Environment="PATH=/home/ubuntu/.local/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/home/ubuntu/.local/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

5. **Start service**
```bash
sudo systemctl daemon-reload
sudo systemctl enable reposcope
sudo systemctl start reposcope
sudo systemctl status reposcope
```

6. **Setup nginx reverse proxy (optional, for custom domain)**
```bash
sudo apt install nginx -y
sudo nano /etc/nginx/sites-available/reposcope
```

Add:
```nginx
server {
    listen 80;
    server_name reposcope.oneidentity.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/reposcope /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

7. **Setup SSL with Let's Encrypt**
```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d reposcope.oneidentity.com
```

### Pros
- ✅ Full control
- ✅ Familiar deployment model
- ✅ Can customize everything

### Cons
- ❌ Manual management
- ❌ No auto-scaling
- ❌ You manage updates

---

## ☁️ **Option 4: Streamlit Cloud (FREE!)**

Streamlit offers free hosting specifically for Streamlit apps.

### Cost
- **FREE** for public apps
- $250/month for private apps with authentication

### Steps

1. **Push code to GitHub**
```bash
git remote add origin https://github.com/your-org/reposcope.git
git push -u origin main
```

2. **Deploy to Streamlit Cloud**
   - Go to https://streamlit.io/cloud
   - Sign in with GitHub
   - Click "New app"
   - Select repository: `your-org/reposcope`
   - Branch: `main`
   - Main file: `app.py`
   - Click "Deploy"

3. **Configure secrets** (for GitHub token)
   - Go to app settings
   - Add secret: `GITHUB_TOKEN`

4. **Get your URL**
   - Streamlit provides: `https://your-org-reposcope.streamlit.app`

### Pros
- ✅ **FREE** for public apps
- ✅ Zero configuration
- ✅ Automatic updates from GitHub
- ✅ Built-in authentication (paid tier)
- ✅ No maintenance

### Cons
- ❌ Public by default (unless paid tier)
- ❌ Less control
- ❌ Streamlit branding

---

## 🏢 **Option 5: Azure App Service**

If OneIdentity uses Microsoft Azure.

### Cost
- ~$13-55/month (B1-B3 tier)

### Steps

1. **Create Azure Web App**
```bash
# Install Azure CLI
pip install azure-cli

# Login
az login

# Create resource group
az group create --name reposcope-rg --location eastus

# Create App Service plan
az appservice plan create --name reposcope-plan --resource-group reposcope-rg --sku B1 --is-linux

# Create web app
az webapp create --name reposcope --resource-group reposcope-rg --plan reposcope-plan --runtime "PYTHON:3.11"

# Configure deployment
az webapp deployment source config --name reposcope --resource-group reposcope-rg --repo-url https://github.com/your-org/reposcope --branch main --manual-integration
```

2. **Configure startup command**
```bash
az webapp config set --name reposcope --resource-group reposcope-rg --startup-file "streamlit run app.py --server.port 8000 --server.address 0.0.0.0"
```

3. **Access**: `https://reposcope.azurewebsites.net`

### Pros
- ✅ Microsoft integration
- ✅ Enterprise features
- ✅ Easy scaling

### Cons
- ❌ More expensive than AWS App Runner
- ❌ Less specialized for Python apps

---

## 📊 **Comparison Table**

| Option | Cost/Month | Setup Time | Maintenance | Best For |
|--------|-----------|------------|-------------|----------|
| **Streamlit Cloud** | FREE | 5 min | None | Quick start, demos |
| **AWS App Runner** | $5-20 | 15 min | Low | Recommended for most |
| **AWS ECS Fargate** | $20-50 | 1-2 hrs | Low | Enterprise production |
| **AWS EC2** | $10-30 | 1 hr | Medium | Full control needed |
| **Azure App Service** | $13-55 | 30 min | Low | Azure shops |

---

## 🔐 **Security Considerations**

### Authentication Options

#### 1. **Corporate VPN** (Recommended)
- Deploy to private subnet
- Require VPN connection
- No additional auth needed

#### 2. **Basic Auth with nginx**
```nginx
location / {
    auth_basic "RepoScope Access";
    auth_basic_user_file /etc/nginx/.htpasswd;
    proxy_pass http://localhost:8501;
}
```

Create users:
```bash
sudo apt install apache2-utils
sudo htpasswd -c /etc/nginx/.htpasswd username
```

#### 3. **OAuth/SAML** (Enterprise)
- Use AWS Cognito or Azure AD
- Integrate with corporate identity
- Requires custom proxy

#### 4. **Streamlit Authentication** (Paid)
- Streamlit Cloud paid tier
- Built-in authentication
- $250/month

### Environment Variables for Secrets
```bash
# Don't hardcode tokens!
export GITHUB_TOKEN="your_token_here"
```

Or use AWS Secrets Manager:
```python
import boto3
from botocore.exceptions import ClientError

def get_secret(secret_name):
    session = boto3.session.Session()
    client = session.client(service_name='secretsmanager', region_name='us-east-1')
    try:
        get_secret_value_response = client.get_secret_value(SecretId=secret_name)
        return get_secret_value_response['SecretString']
    except ClientError as e:
        raise e
```

---

## 📋 **My Recommendation for OneIdentity**

### **Go with AWS App Runner** because:

1. ✅ **Easy like Streamlit Cloud** - Simple deployment
2. ✅ **Professional like EC2** - Full AWS integration
3. ✅ **Cost-effective** - Pay only for usage
4. ✅ **Scalable** - Handles traffic spikes
5. ✅ **Secure** - VPC, IAM, secrets management
6. ✅ **Similar to SPP/SPS** - Same AWS account and credentials

### Quick Start with AWS App Runner

**30-minute deployment:**
1. Create Dockerfile (already done below)
2. Push code to GitHub
3. Open AWS App Runner console
4. Click "Create service" → Connect GitHub
5. Select repository, click Deploy
6. Get URL: `https://reposcope-xxx.us-east-1.awsapprunner.com`
7. Share with team!

---

## 📦 **Required Files for Deployment**

All files below are already created. Commit them to your repository.

---

## 🚀 **Next Steps**

1. Choose deployment method (I recommend **AWS App Runner**)
2. Follow the guide above
3. Configure authentication if needed
4. Share URL with OneIdentity team
5. Set up monitoring (CloudWatch for AWS)

Need help with any specific deployment? Let me know!
