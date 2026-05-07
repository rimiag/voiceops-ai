# VoiceOps AI - Quick Start Guide

## 5-Minute Setup (Local Development)

### Step 1: Clone and Setup

```bash
# Clone repository
git clone <repo-url>
cd "VoiceOps AI"

# Copy environment file
cp .env.example .env

# Edit with your API keys
# OPENAI_API_KEY=sk-...
# TWILIO_ACCOUNT_SID=AC...
# TWILIO_AUTH_TOKEN=...
# SENDGRID_API_KEY=SG...
nano .env
```

### Step 2: Start Services

```bash
# Start all services with Docker Compose
docker-compose -f infra/docker/docker-compose.yml up -d

# Wait for services to be ready
sleep 30

# Check services are running
docker-compose ps
```

### Step 3: Initialize Database

```bash
# Run migrations
docker exec voiceops-backend alembic upgrade head

# Create admin user
docker exec voiceops-backend python -c "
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
print('Admin user created: admin@voiceops.local / Admin@12345')
"
```

### Step 4: Access Services

Open your browser:

| Service | URL | Credentials |
|---------|-----|-------------|
| Backend API | http://localhost:8000 | - |
| API Docs | http://localhost:8000/docs | - |
| Frontend | http://localhost:3000 | admin@voiceops.local / Admin@12345 |
| pgAdmin | http://localhost:5050 | admin@voiceops.local / admin |
| Grafana | http://localhost:3001 | admin / admin |

## First Steps

### 1. Login to Dashboard

```
URL: http://localhost:3000
Email: admin@voiceops.local
Password: Admin@12345
```

### 2. Configure Business Hours

```bash
curl -X POST http://localhost:8000/api/v1/business-hours \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "day_of_week": 0,
    "is_open": true,
    "opening_time": "09:00",
    "closing_time": "17:00"
  }'
```

### 3. Integrate Calendar

Visit Dashboard → Settings → Calendar Integrations:
- Select Google Calendar
- Authorize access
- Select calendar to sync

### 4. Test Twilio Webhook

Configure Twilio console:
1. Voice & Video → Webhooks
2. Primary Handler: `http://localhost:8000/api/v1/telephony/voice`
3. Make a test call

### 5. Create Test Appointment

```bash
curl -X POST http://localhost:8000/api/v1/appointments \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "customer_phone": "+1234567890",
    "title": "Consultation",
    "start_time": "2024-05-10T10:00:00Z",
    "duration_minutes": 30
  }'
```

## Development Workflow

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev

# Run tests
npm test

# Build for production
npm run build
```

### Backend Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Run development server
uvicorn app.main:app --reload

# Run tests
pytest

# Format code
black backend/app
isort backend/app
```

## Common Tasks

### Add New Endpoint

1. Create route in `backend/app/api/v1/endpoints/`
2. Add schema in `backend/app/schemas/`
3. Import in `backend/app/api/v1/router.py`
4. Test with curl or Postman
5. Document in OpenAPI

### Database Migration

```bash
# Generate migration
alembic revision --autogenerate -m "Add new field"

# Review migration file
cat database/migrations/versions/*.py

# Apply migration
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

### Run Tests

```bash
# All tests
pytest

# Specific file
pytest tests/test_appointments.py

# With coverage
pytest --cov=app --cov-report=html

# Watch mode
pytest-watch
```

### View Logs

```bash
# Backend logs
docker-compose logs -f backend

# Database logs
docker-compose logs -f postgres

# All logs
docker-compose logs -f
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>
```

### Database Connection Failed

```bash
# Check if postgres is running
docker-compose ps postgres

# Restart database
docker-compose restart postgres

# Check database logs
docker-compose logs postgres
```

### API Returns 401 Unauthorized

```bash
# Get new token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@voiceops.local",
    "password": "Admin@12345"
  }'

# Use token in headers
curl http://localhost:8000/api/v1/appointments \
  -H "Authorization: Bearer <TOKEN>"
```

### Frontend Cannot Connect to API

Check `.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## Next Steps

1. **Configure Production Environment**
   - Read `docs/DEPLOYMENT.md`
   - Set up AWS account
   - Configure Terraform variables

2. **Set Up CI/CD**
   - Enable GitHub Actions
   - Configure secret variables
   - Test pipeline

3. **Production Deployment**
   - Run Terraform
   - Deploy with Docker
   - Configure domain and SSL

4. **Monitor and Scale**
   - Set up Grafana dashboards
   - Configure alerts
   - Monitor usage metrics

## Support Resources

- **Documentation**: `docs/` directory
- **API Docs**: http://localhost:8000/docs
- **Architecture**: `docs/ARCHITECTURE.md`
- **Deployment**: `docs/DEPLOYMENT.md`
- **Testing**: `docs/TESTING.md`
- **AI Prompts**: `docs/AI_PROMPTS.md`

## Getting Help

- Check existing issues on GitHub
- Read documentation
- Review error logs
- Ask in discussions
- Email: support@voiceops.com

## Code of Conduct

We are committed to providing a welcoming and inspiring community for all. Please read and follow our Code of Conduct.

## License

Proprietary - VoiceOps AI

---

**Happy coding! 🚀**
