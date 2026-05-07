# VoiceOps AI - System Architecture & Design

## Overview

This document outlines the complete architecture of the VoiceOps AI Voice Receptionist SaaS platform, designed for scalability, reliability, and multi-tenant support.

## Architecture Layers

### 1. Presentation Layer (Frontend)

**Technology**: Next.js 14, React, Tailwind CSS

**Components**:
- Dashboard for appointment management
- Call history and transcripts viewer
- Analytics and reporting
- Tenant configuration panel
- Real-time call monitoring

**Key Features**:
- Responsive design
- Dark/light mode
- Real-time updates via WebSocket
- Offline support

### 2. API Layer (Backend)

**Technology**: FastAPI, Python 3.11

**Architecture Pattern**: RESTful API with OpenAPI documentation

**Core Modules**:
- Authentication (JWT)
- Multi-tenant routing
- Business logic services
- External integrations

**Security**:
- Rate limiting
- CORS configuration
- Request validation
- Audit logging

### 3. Business Logic Layer

**Services**:

#### AI Agent Service
- LLM integration (OpenAI GPT-4)
- Intent detection
- Appointment extraction
- Conversation management
- Escalation handling

#### Telephony Service
- Twilio integration
- Call recording
- IVR control
- WebRTC support

#### Notification Service
- SMS (Twilio)
- Email (SendGrid)
- WhatsApp (Twilio Business)
- Push notifications

#### Calendar Service
- Google Calendar sync
- Outlook integration
- Availability checking
- Double-booking prevention

### 4. Data Layer

**Primary Database**: PostgreSQL with Aurora for HA

**Caching**: Redis for sessions and task queue

**File Storage**: AWS S3 for recordings

**Data Models**:
```
Tenant (Multi-tenant isolation)
├── Users (with roles)
├── Calls
├── Appointments
├── BusinessHours
├── CalendarIntegrations
├── NotificationLogs
└── AuditLogs
```

### 5. Integration Layer

**External APIs**:
- **Telephony**: Twilio
- **AI/LLM**: OpenAI
- **STT**: Deepgram
- **TTS**: ElevenLabs
- **Calendar**: Google, Outlook
- **Email**: SendGrid
- **SMS**: Twilio
- **WhatsApp**: Twilio Business

## Data Flow

### Incoming Call Flow

```
1. Customer Calls → Twilio
2. Twilio Webhook → VoiceOps API
3. Verify Request Signature
4. Find Tenant by Phone Number
5. Create Call Record
6. Initialize AI Agent
7. Play Greeting
8. AI Process User Input
9. Generate TwiML Response
10. Update Call Status
11. Send Confirmation
```

### Appointment Booking Flow

```
1. Customer Requests Booking
2. AI Extracts Information
3. Check Calendar Availability
4. Create Appointment Record
5. Send Confirmation (SMS/Email/WhatsApp)
6. Log in Database
7. Trigger Reminder Task
```

### Notification Flow

```
1. Event Triggered (Booking, Reminder, etc.)
2. Queue Notification Task
3. Celery Worker Picks Up
4. Select Channels (SMS, Email, WhatsApp)
5. Send via Respective Services
6. Log Delivery Status
7. Retry Failed Attempts
```

## Infrastructure Architecture

### AWS Architecture

```
┌─────────────────────────────────────────────────────┐
│                  CloudFront CDN                      │
└────────────────┬────────────────────────────────────┘
                 │
    ┌────────────┴────────────┐
    │                         │
┌───┴──────┐           ┌──────┴────┐
│  Route   │           │  Route    │
│  53 DNS  │           │  53 DNS   │
└───┬──────┘           └──────┬────┘
    │                         │
    │         ┌───────────────┴────────────┐
    │         │                            │
┌───┴─────────┴──┐                  ┌──────┴────────┐
│   ALB (HTTP)   │                  │  S3 (Static)  │
└───┬────────────┘                  └───────────────┘
    │
    ├─────────────────────┐
    │                     │
┌───┴──────┐      ┌──────┴────────┐
│ ECS      │      │ ECS           │
│ Backend  │      │ Celery Worker │
│ (2+)     │      │ (1+)          │
└───┬──────┘      └──────┬────────┘
    │                    │
    │  ┌─────────────────┤
    │  │                 │
    │  ▼                 ▼
┌────────────────┐  ┌──────────────┐
│ Aurora RDS     │  │  ElastiCache │
│ (Multi-AZ)     │  │  Redis       │
└────────────────┘  └──────────────┘
    │
    ▼
┌──────────────────────────┐
│  S3 (Recordings)         │
│  Backup Snapshots        │
└──────────────────────────┘
```

### Components

**Networking**:
- VPC with public and private subnets
- NAT Gateway for outbound traffic
- Security Groups for network isolation

**Compute**:
- ECS Fargate for container orchestration
- Auto-scaling based on metrics
- Container health checks

**Database**:
- Aurora PostgreSQL cluster
- Read replicas for scaling
- Automated backups
- Point-in-time recovery

**Caching**:
- ElastiCache Redis cluster
- Session management
- Task queue

**Storage**:
- S3 for call recordings
- Versioning enabled
- Encryption at rest
- Lifecycle policies

**Monitoring**:
- CloudWatch for logs and metrics
- Prometheus for application metrics
- Grafana for dashboards
- Alarms and notifications

## Scaling Strategy

### Horizontal Scaling

1. **API Servers**: ECS auto-scaling based on CPU/memory
2. **Database**: Aurora read replicas
3. **Cache**: ElastiCache cluster with replication
4. **Workers**: Celery worker scaling

### Vertical Scaling

1. **Container**: Increase task CPU/memory
2. **Database**: Upgrade instance class
3. **Cache**: Upgrade node type

### Load Distribution

- ALB routes traffic to ECS tasks
- Connection pooling for database
- Redis pub/sub for worker communication

## Security Architecture

### Network Security

- VPC isolation
- Security groups with least privilege
- Private subnets for databases
- VPN for management access

### Application Security

- JWT tokens with expiration
- Rate limiting per API endpoint
- Request validation
- CORS configuration
- Security headers

### Data Security

- Encryption in transit (TLS 1.2+)
- Encryption at rest (AES-256)
- Database encryption
- S3 bucket encryption
- Secrets management via AWS Secrets Manager

### Compliance

- Audit logging
- Data retention policies
- GDPR-compliant architecture
- HIPAA-ready design
- Regular security audits

## Disaster Recovery

### RTO & RPO Targets

- **RTO**: 15 minutes
- **RPO**: 5 minutes

### Backup Strategy

1. **Database**: Automated daily snapshots + transaction logs
2. **Configuration**: Version controlled in Git
3. **Recordings**: S3 with cross-region replication
4. **Application Code**: GitHub with CI/CD

### Recovery Procedures

1. **Database Failure**: Promote read replica
2. **Service Failure**: ECS auto-restart + ALB
3. **Region Failure**: Cross-region failover

## Performance Optimization

### Caching Strategy

- Redis for session management
- API response caching
- Database query result caching
- CDN for static assets

### Database Optimization

- Indexing on frequently queried columns
- Connection pooling (20 connections)
- Query optimization and monitoring
- Slow query logging

### API Optimization

- Response pagination
- Gzip compression
- Field selection (sparse fieldsets)
- Batch operations where possible

## Monitoring & Observability

### Metrics

- API response times (p50, p95, p99)
- Database query performance
- Cache hit ratios
- Error rates
- Call success rates
- Appointment booking rates

### Logging

- Application logs (JSON format)
- Access logs
- Error tracking via Sentry
- Audit trail for compliance

### Alerting

- CPU/Memory thresholds
- Error rate spike detection
- Database connection pool exhaustion
- Failed API calls
- Deployment notifications

## CI/CD Pipeline

```
Code Commit
    ↓
GitHub Actions
    ↓
├─ Lint & Format Check
├─ Unit Tests
├─ Integration Tests
├─ Security Scan
└─ Build & Push Docker Image
    ↓
Deploy to Dev/Staging
    ↓
Smoke Tests
    ↓
Manual Approval
    ↓
Deploy to Production
    ↓
Health Checks
    ↓
Monitoring & Metrics
```

## Cost Optimization

1. Reserved instances for baseline load
2. Spot instances for workers
3. Auto-scaling to match demand
4. S3 lifecycle policies
5. CloudFront caching
6. Database query optimization
7. Monitoring for waste

## Future Enhancements

1. Voice cloning for branded voice
2. Advanced sentiment analysis
3. CRM integration
4. Multi-language support
5. Advanced analytics
6. Knowledge base integration
7. Custom workflows per business
