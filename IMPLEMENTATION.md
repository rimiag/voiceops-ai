# VoiceOps AI - Complete Implementation Guide

## Overview

This guide provides step-by-step instructions to take the VoiceOps AI platform from development to production.

## Phase 1: Local Development (Days 1-3)

### Day 1: Setup & Verification

#### 1.1 Prerequisites
```bash
# Verify installations
python --version          # Python 3.11+
node --version           # Node 18+
docker --version         # Latest
docker-compose --version # Latest
git --version           # Latest
```

#### 1.2 Clone & Initialize
```bash
# Clone repository
git clone <repo-url>
cd "VoiceOps AI"

# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env

# Required variables:
# OPENAI_API_KEY=sk-...
# TWILIO_ACCOUNT_SID=AC...
# TWILIO_AUTH_TOKEN=...
# SENDGRID_API_KEY=SG...
# DATABASE_URL=postgresql://user:pass@localhost/db
# REDIS_URL=redis://localhost:6379/0
```

#### 1.3 Start Services
```bash
# Start Docker Compose stack
docker-compose -f infra/docker/docker-compose.yml up -d

# Wait for services (2-3 minutes)
sleep 180

# Verify services
docker-compose ps
```

#### 1.4 Initialize Database
```bash
# Run migrations
docker exec voiceops-backend bash -c "cd backend && alembic upgrade head"

# Create super admin
docker exec voiceops-backend bash -c "cd backend && python << 'EOF'
from app.core.database import SessionLocal
from app.models import Tenant, User
from app.core.security import hash_password
import uuid

db = SessionLocal()
tenant = Tenant(
    id=str(uuid.uuid4()),
    name='Test Tenant',
    slug='test-tenant',
    status='active'
)
db.add(tenant)
db.flush()

user = User(
    id=str(uuid.uuid4()),
    tenant_id=tenant.id,
    email='admin@voiceops.local',
    hashed_password=hash_password('Admin@12345'),
    full_name='Admin User',
    role='tenant_admin',
    is_active=True
)
db.add(user)
db.commit()
print('✓ Admin user created')
EOF"
```

#### 1.5 Verify API
```bash
# Test health endpoint
curl http://localhost:8000/health

# Get API documentation
open http://localhost:8000/docs

# Test login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@voiceops.local",
    "password": "Admin@12345"
  }' | jq .

# Save token for next requests
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@voiceops.local","password":"Admin@12345"}' \
  | jq -r '.access_token')
```

### Day 2: Backend Development

#### 2.1 Celery Task Setup
```bash
# Create tasks file
touch backend/app/tasks/__init__.py

# Implement task definitions:
# - Appointment reminders (scheduled)
# - Email/SMS delivery (async)
# - Calendar sync (scheduled)
# - Usage metrics aggregation (scheduled)
```

#### 2.2 Create Business Logic Tests
```bash
# Create tests directory
mkdir -p backend/tests

# Create test files:
# - test_auth.py
# - test_appointments.py
# - test_calls.py
# - test_ai_agent.py
# - test_notifications.py

# Run tests
docker exec voiceops-backend bash -c "cd backend && pytest tests/ -v"
```

#### 2.3 API Documentation
```bash
# Verify Swagger docs at http://localhost:8000/docs

# Test each endpoint with curl
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/appointments

# Document any issues
```

### Day 3: Frontend Development

#### 3.1 Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Verify at http://localhost:3000
```

#### 3.2 Create Basic Components
```bash
# Create structure
mkdir -p components pages/api lib hooks

# Create essential components:
# - pages/login.tsx
# - pages/dashboard.tsx
# - pages/appointments/index.tsx
# - pages/appointments/new.tsx
# - pages/calls/index.tsx
# - components/Navbar.tsx
# - components/Layout.tsx
# - hooks/useAuth.ts
# - lib/api.ts (API client)
```

#### 3.3 Implement Authentication
```javascript
// lib/api.ts
import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL;

const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' }
});

// Add token interceptor
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default api;
```

## Phase 2: Integration & Testing (Days 4-6)

### Day 4: Third-Party Integrations

#### 4.1 Twilio Integration
```bash
# Get Twilio credentials
# - Account SID: ACxxxxxxx
# - Auth Token: xxxxxxx
# - Phone Number: +1234567890

# Update .env
TWILIO_ACCOUNT_SID=ACxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxx
TWILIO_PHONE_NUMBER=+1234567890

# Configure webhook in Twilio Console:
# Voice & Video → Webhooks
# Primary Handler: http://<your-domain>/api/v1/telephony/voice
# Status Callback: http://<your-domain>/api/v1/telephony/status

# Test webhook
curl -X POST http://localhost:8000/api/v1/telephony/test
```

#### 4.2 OpenAI Integration
```bash
# Get OpenAI API key
# - Visit https://platform.openai.com/api-keys

# Update .env
OPENAI_API_KEY=sk-xxxxxxx
OPENAI_MODEL=gpt-4-turbo-preview

# Test integration
curl -X POST http://localhost:8000/api/v1/ai/test \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, how can you help?"}'
```

#### 4.3 SendGrid Integration
```bash
# Get SendGrid API key
# - Visit https://sendgrid.com/

# Update .env
SENDGRID_API_KEY=SG.xxxxxxx
SENDGRID_FROM_EMAIL=noreply@voiceops.com

# Test email
curl -X POST http://localhost:8000/api/v1/notifications/test-email \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"to_email": "test@example.com"}'
```

#### 4.4 Google Calendar Integration
```bash
# Get Google Calendar credentials
# - Visit https://console.cloud.google.com/
# - Create OAuth 2.0 credentials
# - Get Client ID and Client Secret

# Update .env
GOOGLE_CALENDAR_CLIENT_ID=xxxxx.apps.googleusercontent.com
GOOGLE_CALENDAR_CLIENT_SECRET=xxxxx

# Test in UI:
# - Settings → Calendar Integration
# - Click "Connect Google Calendar"
```

### Day 5: Testing & Quality Assurance

#### 5.1 Unit Tests
```bash
# Backend tests
docker exec voiceops-backend bash -c "cd backend && pytest tests/ -v --cov=app"

# Frontend tests
npm test -- --coverage

# View coverage report
open htmlcov/index.html  # backend
open coverage/index.html # frontend
```

#### 5.2 Integration Tests
```bash
# Test end-to-end appointment flow
# 1. Create appointment via API
# 2. Verify in database
# 3. Check notification sent
# 4. Verify calendar sync

# Create test script
cat > backend/tests/test_e2e.py << 'EOF'
def test_appointment_flow(client, auth_token):
    # Create appointment
    response = client.post(
        "/api/v1/appointments",
        json={...},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 201
    
    # Verify notification
    # Verify calendar sync
    # Verify in database
EOF
```

#### 5.3 Security Audit
```bash
# Scan for vulnerabilities
pip-audit -r backend/requirements.txt
npm audit

# Check OWASP compliance
# - Verify HTTPS only
# - Check CORS configuration
# - Verify JWT expiration
# - Check password hashing

# Run security scan
docker run -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image voiceops-backend:latest
```

### Day 6: Load Testing

#### 6.1 Performance Testing
```bash
# Create load test
pip install locust

cat > backend/tests/locustfile.py << 'EOF'
from locust import HttpUser, task, between

class VoiceOpsUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def get_appointments(self):
        self.client.get(
            "/api/v1/appointments",
            headers={"Authorization": f"Bearer {token}"}
        )
    
    @task
    def get_calls(self):
        self.client.get(
            "/api/v1/calls",
            headers={"Authorization": f"Bearer {token}"}
        )
EOF

# Run load test
locust -f backend/tests/locustfile.py -u 100 -r 10
```

#### 6.2 Database Optimization
```bash
# Check slow queries
docker exec postgres psql -U voiceopsadmin -d voiceopsdb << 'EOF'
SELECT query, calls, mean_time 
FROM pg_stat_statements 
ORDER BY mean_time DESC LIMIT 10;
EOF

# Create indexes if needed
docker exec postgres psql -U voiceopsadmin -d voiceopsdb << 'EOF'
CREATE INDEX idx_appointments_tenant_status 
ON appointments(tenant_id, status);
EOF
```

## Phase 3: Deployment (Days 7-8)

### Day 7: AWS Setup

#### 7.1 Prepare AWS Account
```bash
# Create AWS account at https://aws.amazon.com

# Configure AWS CLI
aws configure
# Enter: Access Key ID, Secret Access Key, Region (us-east-1), Output (json)

# Verify connection
aws sts get-caller-identity
```

#### 7.2 Terraform Preparation
```bash
# Create terraform variables file
cat > infra/terraform/production.tfvars << 'EOF'
aws_region              = "us-east-1"
project_name            = "voiceops"
environment             = "production"
vpc_cidr                = "10.0.0.0/16"
private_subnet_cidrs    = ["10.0.1.0/24", "10.0.2.0/24"]
public_subnet_cidrs     = ["10.0.101.0/24", "10.0.102.0/24"]
db_username             = "voiceopsadmin"
db_password             = "GenerateSecurePassword123!"
redis_node_type         = "cache.t3.micro"
ecs_desired_count       = 2
ecs_max_capacity        = 10
instance_type           = "t3.small"
EOF

# Initialize Terraform
cd infra/terraform
terraform init

# Validate configuration
terraform validate

# Plan deployment
terraform plan -var-file="production.tfvars" -out=tfplan
```

#### 7.3 Deploy Infrastructure
```bash
# Review plan carefully
terraform show tfplan

# Apply infrastructure
terraform apply tfplan

# Save outputs
terraform output -json > deployment-outputs.json
```

#### 7.4 Build and Push Docker Images
```bash
# Get AWS account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Create ECR repositories
aws ecr create-repository --repository-name voiceops-backend
aws ecr create-repository --repository-name voiceops-frontend

# Build images
docker build -f infra/docker/Dockerfile.backend -t voiceops-backend:1.0.0 .
docker build -f infra/docker/Dockerfile.frontend -t voiceops-frontend:1.0.0 frontend/

# Tag for ECR
docker tag voiceops-backend:1.0.0 \
  $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/voiceops-backend:1.0.0

docker tag voiceops-frontend:1.0.0 \
  $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/voiceops-frontend:1.0.0

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Push images
docker push $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/voiceops-backend:1.0.0
docker push $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/voiceops-frontend:1.0.0
```

### Day 8: Final Deployment

#### 8.1 Database Migration
```bash
# Get RDS endpoint
RDS_ENDPOINT=$(terraform output -raw rds_endpoint)

# Connect and run migrations
PGPASSWORD=<password> psql \
  -h $RDS_ENDPOINT \
  -U voiceopsadmin \
  -d voiceopsdb \
  -f backend/database/migrations/init.sql

# Or use alembic
PGPASSWORD=<password> alembic \
  -n production \
  upgrade head
```

#### 8.2 Configure Secrets
```bash
# Create Secrets Manager entries for sensitive data
aws secretsmanager create-secret \
  --name voiceops/production/secrets \
  --secret-string '{
    "OPENAI_API_KEY": "sk-...",
    "TWILIO_AUTH_TOKEN": "...",
    "SENDGRID_API_KEY": "SG...",
    "DB_PASSWORD": "..."
  }'
```

#### 8.3 Deploy Services
```bash
# Get RDS and Redis endpoints
RDS_ENDPOINT=$(terraform output -raw rds_endpoint)
REDIS_ENDPOINT=$(terraform output -raw redis_endpoint)

# Create ECS task definition
aws ecs register-task-definition \
  --cli-input-json file://infra/ecs/task-definition.json

# Create ECS service
aws ecs create-service \
  --cluster voiceops-production \
  --service-name voiceops-backend \
  --task-definition voiceops-backend:1 \
  --desired-count 2 \
  --launch-type FARGATE

# Verify deployment
aws ecs describe-services \
  --cluster voiceops-production \
  --services voiceops-backend
```

#### 8.4 Configure Domain & SSL
```bash
# Request SSL certificate
aws acm request-certificate \
  --domain-name api.voiceops.com \
  --validation-method DNS

# Update Route 53 with ALB DNS
ALB_DNS=$(terraform output -raw alb_dns_name)

aws route53 change-resource-record-sets \
  --hosted-zone-id Z123456ABC \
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
```

#### 8.5 Post-Deployment Verification
```bash
# Health checks
curl https://api.voiceops.com/health
curl https://voiceops.com/

# Create test appointment
curl -X POST https://api.voiceops.com/api/v1/appointments \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"customer_name": "Test", ...}'

# Monitor logs
aws logs tail /ecs/voiceops-backend --follow

# Check CloudWatch metrics
# - CPU: should be < 70%
# - Memory: should be < 80%
# - Requests: should be healthy
# - Errors: should be < 1%
```

## Phase 4: Post-Deployment (Ongoing)

### Monitoring
- Set up CloudWatch alarms
- Configure Grafana dashboards
- Set up Slack notifications
- Monitor application performance

### Maintenance
- Daily: Check logs and metrics
- Weekly: Review security updates
- Monthly: Database maintenance, backup testing
- Quarterly: Security audit

### Scaling
- Monitor usage trends
- Scale ECS tasks as needed
- Optimize database queries
- Add caching as needed

## Troubleshooting

### Common Issues

**Docker containers won't start**
```bash
# Check logs
docker-compose logs backend

# Restart services
docker-compose restart backend
```

**Database connection failed**
```bash
# Verify credentials
psql -h localhost -U voiceopsadmin -d voiceopsdb

# Check PostgreSQL status
docker-compose ps postgres
```

**API returning 401**
```bash
# Get new token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{...}' | jq -r '.access_token')
```

**Frontend can't connect to API**
```bash
# Check NEXT_PUBLIC_API_URL
echo $NEXT_PUBLIC_API_URL

# Verify API is running
curl http://localhost:8000/health
```

## Support

For issues or questions:
1. Check documentation in `docs/`
2. Review API docs at `/docs`
3. Check GitHub issues
4. Contact support@voiceops.com

---

**Congratulations! VoiceOps AI is now deployed and ready for use!** 🎉
