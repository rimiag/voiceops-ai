# VoiceOps AI - AI Voice Receptionist SaaS Platform

## Overview

VoiceOps AI is a production-ready SaaS platform that provides an intelligent AI voice receptionist for service-based businesses. The system automatically answers phone calls, understands customer requests, books appointments, and sends confirmations.

### Key Features

- **Automated Call Handling**: AI-powered voice recognition and response
- **Appointment Management**: Smart calendar integration and availability checking
- **Multi-Tenant SaaS**: Complete tenant isolation with separate data and configurations
- **Admin Dashboard**: Modern React-based management interface
- **Integrations**: Twilio, Google Calendar, SendGrid, WhatsApp, and more
- **Analytics**: Call metrics, appointment tracking, and revenue analytics
- **Scalable Architecture**: Container-based deployment with Kubernetes support

## Project Structure

```
VoiceOps AI/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   ├── middleware/     # Custom middleware
│   │   ├── core/           # Core utilities
│   │   └── main.py         # FastAPI app
│   ├── tests/              # Test suite
│   └── requirements.txt    # Python dependencies
│
├── frontend/               # Next.js dashboard
│   ├── pages/             # Next.js pages
│   ├── components/        # React components
│   ├── lib/               # Utilities
│   ├── public/            # Static assets
│   └── package.json       # Node dependencies
│
├── database/
│   └── migrations/        # Alembic migrations
│
├── infra/
│   ├── docker/            # Docker files
│   ├── terraform/         # AWS IaC
│   └── k8s/              # Kubernetes manifests
│
├── docs/                  # Documentation
└── .env.example          # Environment template
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- AWS Account (for production deployment)
- Twilio Account
- OpenAI API Key

### Local Development Setup

1. **Clone and Setup**
```bash
# Clone repository
git clone <repository-url>
cd "VoiceOps AI"

# Copy environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

2. **Start Services with Docker Compose**
```bash
# Start all services
docker-compose -f infra/docker/docker-compose.yml up -d

# View logs
docker-compose logs -f backend
```

3. **Access Services**
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Frontend Dashboard: http://localhost:3000
- pgAdmin: http://localhost:5050
- Grafana: http://localhost:3001

## Backend Development

### Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# Create .env file
cp .env.example .env
```

### Running Backend

```bash
# Development with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production
gunicorn app.main:app -w 4 -b 0.0.0.0:8000
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_appointments.py
```

## Frontend Development

### Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
```

### Running Frontend

```bash
# Development
npm run dev

# Build for production
npm run build

# Start production build
npm start
```

## API Documentation

### Authentication

All API endpoints require JWT authentication.

**Login**
```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}

# Response
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": { ... }
}
```

**Using Token**
```bash
Authorization: Bearer <access_token>
```

### Key Endpoints

#### Appointments
```bash
# List appointments
GET /api/v1/appointments
Authorization: Bearer <token>

# Create appointment
POST /api/v1/appointments
Authorization: Bearer <token>
Content-Type: application/json

{
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "customer_phone": "+1234567890",
  "title": "Consultation",
  "start_time": "2024-05-10T10:00:00Z",
  "duration_minutes": 30
}

# Reschedule appointment
POST /api/v1/appointments/{id}/reschedule
Authorization: Bearer <token>

{
  "new_start_time": "2024-05-10T14:00:00Z",
  "reason": "Customer requested"
}

# Cancel appointment
POST /api/v1/appointments/{id}/cancel
Authorization: Bearer <token>

{
  "reason": "Cancelled by customer"
}
```

#### Calls
```bash
# List calls
GET /api/v1/calls?status=answered&limit=50

# Get call details
GET /api/v1/calls/{call_id}

# Get call transcript
GET /api/v1/calls/{call_id}/transcript

# Get call recording
GET /api/v1/calls/{call_id}/recording

# Get call statistics
GET /api/v1/calls/stats/summary?days=30
```

#### Analytics
```bash
# Call analytics
GET /api/v1/analytics/calls?days=30

# Appointment analytics
GET /api/v1/analytics/appointments?days=30

# Dashboard summary
GET /api/v1/analytics/dashboard

# Revenue analytics
GET /api/v1/analytics/revenue?months=12
```

## Configuration

### Environment Variables

Key variables to configure:

```env
# Database
DATABASE_URL=postgresql://user:password@host/db

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview

# Twilio
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+1234567890

# Email (SendGrid)
SENDGRID_API_KEY=SG...
SENDGRID_FROM_EMAIL=noreply@voiceops.com

# Feature Flags
ENABLE_CALL_RECORDING=true
ENABLE_SENTIMENT_ANALYSIS=true
ENABLE_LIVE_AGENT_TAKEOVER=true
```

## Deployment

### Docker Deployment

```bash
# Build image
docker build -f infra/docker/Dockerfile.backend -t voiceops-backend:latest .

# Push to registry
docker tag voiceops-backend:latest <registry>/voiceops-backend:latest
docker push <registry>/voiceops-backend:latest

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql://... \
  -e OPENAI_API_KEY=sk-... \
  voiceops-backend:latest
```

### AWS Deployment with Terraform

```bash
cd infra/terraform

# Initialize Terraform
terraform init

# Plan deployment
terraform plan -var-file="production.tfvars" -out=plan.tfplan

# Apply infrastructure
terraform apply plan.tfplan

# Get outputs
terraform output
```

### Kubernetes Deployment

```bash
# Create namespace
kubectl create namespace voiceops

# Deploy using Helm or kubectl
kubectl apply -f infra/k8s/deployment.yaml

# Check status
kubectl get pods -n voiceops

# View logs
kubectl logs -f deployment/voiceops-backend -n voiceops
```

## Security

### API Security

- JWT token-based authentication
- Rate limiting (100 requests/minute per IP)
- CORS configuration
- HTTPS enforcement in production
- SQL injection prevention via ORM
- CSRF protection
- Secure password hashing (bcrypt)

### Data Protection

- Encrypted database connections
- S3 encryption for call recordings
- PII encryption in database
- Audit logging for compliance
- GDPR/HIPAA-ready structure

### Best Practices

1. Rotate secrets regularly
2. Use environment variables for sensitive data
3. Enable API key rotation
4. Implement rate limiting
5. Monitor audit logs
6. Regular security audits
7. Keep dependencies updated

## Monitoring and Logging

### Logging

- Application logs: `/logs/voiceops.log`
- Sentry integration for error tracking
- Structured JSON logging
- Log levels: DEBUG, INFO, WARNING, ERROR

### Monitoring Stack

- **Prometheus**: Metrics collection
- **Grafana**: Dashboards and alerts
- **CloudWatch**: AWS-native monitoring

### Key Metrics

- API response time
- Database query performance
- Call duration and success rate
- Appointment booking rate
- System resource usage
- Error rates by endpoint

## Scaling Considerations

### Horizontal Scaling

- Stateless backend services
- Database connection pooling
- Redis caching for sessions
- Load balancer (ALB) for traffic distribution

### Vertical Scaling

- Database: Aurora PostgreSQL auto-scaling
- Cache: ElastiCache cluster with replication
- Container: ECS task CPU/memory scaling

## Troubleshooting

### Common Issues

**Database Connection Failed**
```bash
# Check database service
docker-compose ps

# View database logs
docker-compose logs postgres

# Test connection
psql -h localhost -U voiceops -d voiceops_db
```

**API Not Responding**
```bash
# Check backend logs
docker-compose logs backend

# Verify health check
curl http://localhost:8000/health

# Check database migration status
alembic current
```

**Frontend Cannot Connect to API**
```bash
# Verify .env.local has correct API URL
cat .env.local

# Check CORS headers
curl -i http://localhost:8000/health
```

## Contributing

1. Create feature branch: `git checkout -b feature/your-feature`
2. Follow code style: `black --line-length 100`
3. Add tests for new features
4. Submit pull request with description

## License

Proprietary - VoiceOps AI

## Support

- Email: support@voiceops.com
- Documentation: https://docs.voiceops.com
- Status: https://status.voiceops.com
