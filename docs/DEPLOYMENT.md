# VoiceOps AI - Deployment Guide

## Pre-Deployment Checklist

- [ ] All environment variables configured
- [ ] AWS account set up
- [ ] Database credentials secured
- [ ] API keys obtained (OpenAI, Twilio, etc.)
- [ ] Domain registered
- [ ] SSL certificate ready
- [ ] Monitoring configured
- [ ] Backup strategy implemented
- [ ] Security audit completed

## AWS Deployment

### 1. Initial Setup

```bash
# Install AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Configure AWS credentials
aws configure
# Enter: Access Key ID, Secret Access Key, Region, Output format

# Install Terraform
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/
```

### 2. Terraform Deployment

```bash
cd infra/terraform

# Create terraform variables file
cat > production.tfvars << EOF
aws_region     = "us-east-1"
project_name   = "voiceops"
environment    = "production"
db_password    = "SecurePassword123!"
ecs_desired_count = 2
EOF

# Initialize Terraform
terraform init

# Validate configuration
terraform validate

# Plan deployment
terraform plan -var-file="production.tfvars" -out=tfplan

# Review the plan carefully, then apply
terraform apply tfplan

# Save outputs
terraform output > deployment-outputs.txt
```

### 3. Backend Deployment

```bash
# Get outputs from Terraform
ALB_DNS=$(terraform output -raw alb_dns_name)
RDS_ENDPOINT=$(terraform output -raw rds_endpoint)
REDIS_ENDPOINT=$(terraform output -raw redis_endpoint)

# Create ECR repository
aws ecr create-repository --repository-name voiceops-backend --region us-east-1

# Build and push Docker image
cd ../../
docker build -f infra/docker/Dockerfile.backend -t voiceops-backend:1.0.0 .
docker tag voiceops-backend:1.0.0 $(aws sts get-caller-identity --query Account --output text).dkr.ecr.us-east-1.amazonaws.com/voiceops-backend:1.0.0

# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $(aws sts get-caller-identity --query Account --output text).dkr.ecr.us-east-1.amazonaws.com

# Push image
docker push $(aws sts get-caller-identity --query Account --output text).dkr.ecr.us-east-1.amazonaws.com/voiceops-backend:1.0.0

# Create ECS task definition
aws ecs register-task-definition --cli-input-json file://infra/k8s/ecs-task-definition.json

# Create ECS service
aws ecs create-service \
  --cluster voiceops-cluster \
  --service-name voiceops-backend \
  --task-definition voiceops-backend:1 \
  --desired-count 2 \
  --load-balancers targetGroupArn=arn:aws:elasticloadbalancing:us-east-1:ACCOUNT:targetgroup/voiceops-backend-tg/abc123,containerName=backend,containerPort=8000
```

### 4. Database Setup

```bash
# Get RDS endpoint
POSTGRES_HOST=$(terraform output -raw rds_endpoint)

# Connect to database
PGPASSWORD=<password> psql -h $POSTGRES_HOST -U voiceopsadmin -d voiceopsdb

# Run migrations
cd backend
alembic upgrade head
```

### 5. Frontend Deployment

```bash
cd frontend

# Build Next.js app
npm run build

# Deploy to S3 and CloudFront
aws s3 sync out/ s3://voiceops-frontend-bucket/ --delete

# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id E123456 \
  --paths "/*"
```

### 6. Domain and SSL

```bash
# Update Route 53
aws route53 change-resource-record-sets \
  --hosted-zone-id Z123456 \
  --change-batch '{
    "Changes": [{
      "Action": "CREATE",
      "ResourceRecordSet": {
        "Name": "api.voiceops.com",
        "Type": "CNAME",
        "TTL": 300,
        "ResourceRecords": [{"Value": "'$ALB_DNS'"}]
      }
    }]
  }'

# Request SSL certificate via ACM
aws acm request-certificate \
  --domain-name api.voiceops.com \
  --subject-alternative-names www.voiceops.com \
  --validation-method DNS
```

### 7. Monitoring Setup

```bash
# Enable CloudWatch detailed monitoring
aws monitoring put-metric-alarm \
  --alarm-name voiceops-high-error-rate \
  --alarm-description "Alert when error rate exceeds 5%" \
  --metric-name ErrorCount \
  --namespace VoiceOps \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold

# Set up Sentry
# Visit https://sentry.io and create project
# Get DSN and add to environment variables
```

## Kubernetes Deployment

### 1. Cluster Setup

```bash
# Create EKS cluster
eksctl create cluster --name voiceops --region us-east-1 --nodes 3 --node-type t3.medium

# Update kubeconfig
aws eks update-kubeconfig --name voiceops --region us-east-1

# Verify connection
kubectl get nodes
```

### 2. Namespace and Secrets

```bash
# Create namespace
kubectl create namespace voiceops

# Create secrets
kubectl create secret generic voiceops-secrets \
  --from-literal=db-password=SecurePassword \
  --from-literal=openai-key=sk-... \
  --from-literal=twilio-sid=AC... \
  -n voiceops
```

### 3. Deploy Application

```bash
# Apply manifests
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/postgres-statefulset.yaml
kubectl apply -f infra/k8s/redis-deployment.yaml
kubectl apply -f infra/k8s/backend-deployment.yaml
kubectl apply -f infra/k8s/frontend-deployment.yaml

# Verify deployments
kubectl get deployments -n voiceops
kubectl get pods -n voiceops

# View logs
kubectl logs -f deployment/voiceops-backend -n voiceops
```

## Post-Deployment

### 1. Health Checks

```bash
# Check backend health
curl https://api.voiceops.com/health

# Check frontend
curl https://voiceops.com/

# Check database
psql -h $POSTGRES_HOST -U voiceopsadmin -d voiceopsdb -c "SELECT 1"

# Check Redis
redis-cli -h $REDIS_HOST ping
```

### 2. Create Admin User

```bash
# Access backend container
kubectl exec -it pod/voiceops-backend-xyz -n voiceops -- bash

# Create super admin
python -c "
from app.core.database import SessionLocal
from app.models import Tenant, User
from app.core.security import hash_password
import uuid

db = SessionLocal()
tenant = Tenant(
    id=str(uuid.uuid4()),
    name='VoiceOps Admin',
    slug='voiceops-admin',
    status='active'
)
db.add(tenant)
db.flush()

admin = User(
    id=str(uuid.uuid4()),
    tenant_id=tenant.id,
    email='admin@voiceops.com',
    hashed_password=hash_password('AdminPassword123!'),
    full_name='Admin User',
    role='super_admin'
)
db.add(admin)
db.commit()
print(f'Admin user created: {admin.email}')
"
```

### 3. Configure Twilio Webhook

```bash
# Set webhook URL in Twilio Console
# Voice & Video → Webhooks
# Primary Handler: https://api.voiceops.com/api/v1/telephony/voice
# Status Callback: https://api.voiceops.com/api/v1/telephony/status
```

### 4. Initialize Business Hours

```bash
# Using API
curl -X POST https://api.voiceops.com/api/v1/business-hours \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "day_of_week": 0,
    "is_open": true,
    "opening_time": "09:00",
    "closing_time": "17:00"
  }'
```

## Rollback Procedure

### If Deployment Fails

```bash
# ECS Rollback
aws ecs update-service \
  --cluster voiceops-cluster \
  --service voiceops-backend \
  --force-new-deployment \
  --force-new-deployment-action force-new-deployment

# Or revert to previous task definition
aws ecs update-service \
  --cluster voiceops-cluster \
  --service voiceops-backend \
  --task-definition voiceops-backend:PREVIOUS_VERSION
```

### Database Rollback

```bash
# Downgrade database schema
alembic downgrade -1
```

### Kubernetes Rollback

```bash
# Check rollout history
kubectl rollout history deployment/voiceops-backend -n voiceops

# Rollback to previous version
kubectl rollout undo deployment/voiceops-backend -n voiceops

# Verify rollback
kubectl rollout status deployment/voiceops-backend -n voiceops
```

## Maintenance

### Regular Updates

```bash
# Update dependencies
pip install --upgrade -r backend/requirements.txt
npm update --prefix frontend

# Run security scans
pip audit
npm audit

# Update Docker base images
docker pull python:3.11-slim
docker pull node:18-alpine
```

### Database Maintenance

```bash
# Analyze tables (monthly)
ANALYZE;

# Vacuum (weekly)
VACUUM FULL;

# Check table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables 
WHERE schemaname = 'public' 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Backup Verification

```bash
# Test restore procedure monthly
# Restore from snapshot to test instance
# Verify data integrity
# Delete test instance
```

## Troubleshooting

### Service Won't Start

```bash
# Check logs
kubectl logs deployment/voiceops-backend -n voiceops

# Check events
kubectl describe pod <pod-name> -n voiceops

# Check resources
kubectl top nodes
kubectl top pods -n voiceops
```

### Database Connection Issues

```bash
# Verify security group rules
aws ec2 describe-security-groups

# Test connection
telnet $POSTGRES_HOST 5432

# Check database status
aws rds describe-db-clusters --query 'DBClusters[0].Status'
```

### Memory/CPU Issues

```bash
# Check container limits
kubectl describe pod <pod-name> -n voiceops

# View resource usage
kubectl top pods -n voiceops

# Increase resources
kubectl set resources deployment voiceops-backend \
  -n voiceops \
  --limits=cpu=500m,memory=512Mi \
  --requests=cpu=250m,memory=256Mi
```

## Support

For deployment issues, contact: deployments@voiceops.com
