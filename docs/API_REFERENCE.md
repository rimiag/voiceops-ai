# VoiceOps AI - API Reference

Base URL: `https://api.voiceops.com/api/v1` (Production) or `http://localhost:8000/api/v1` (Local)

## Authentication

All endpoints (except auth) require `Authorization` header:

```
Authorization: Bearer <access_token>
```

### Login

```http
POST /auth/login
Content-Type: application/json

{
  "email": "admin@voiceops.com",
  "password": "SecurePassword123!"
}

Response:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "uuid",
    "email": "admin@voiceops.com",
    "full_name": "Admin User",
    "role": "tenant_admin",
    "tenant_id": "uuid"
  }
}
```

### Register

```http
POST /auth/register
Content-Type: application/json

{
  "email": "newuser@example.com",
  "password": "SecurePassword123!",
  "full_name": "New User",
  "tenant_name": "My Company",
  "tenant_slug": "my-company"
}

Response:
{
  "access_token": "...",
  "user": { ... },
  "tenant": {
    "id": "uuid",
    "name": "My Company",
    "slug": "my-company"
  }
}
```

### Refresh Token

```http
POST /auth/refresh
Authorization: Bearer <refresh_token>

Response:
{
  "access_token": "...",
  "token_type": "bearer"
}
```

### Get Current User

```http
GET /auth/me
Authorization: Bearer <access_token>

Response:
{
  "id": "uuid",
  "email": "admin@voiceops.com",
  "full_name": "Admin User",
  "role": "tenant_admin",
  "tenant_id": "uuid",
  "is_active": true
}
```

## Users

### List Users

```http
GET /users
Authorization: Bearer <access_token>

Query Parameters:
  - skip: 0
  - limit: 100
  - role: optional (super_admin, tenant_admin, staff, agent)

Response:
{
  "total": 5,
  "skip": 0,
  "limit": 100,
  "items": [
    {
      "id": "uuid",
      "email": "user@example.com",
      "full_name": "User Name",
      "role": "staff",
      "is_active": true
    }
  ]
}
```

### Create User

```http
POST /users
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "email": "newuser@example.com",
  "password": "SecurePassword123!",
  "full_name": "New User",
  "role": "staff"
}

Response:
{
  "id": "uuid",
  "email": "newuser@example.com",
  "full_name": "New User",
  "role": "staff",
  "tenant_id": "uuid"
}
```

### Get User

```http
GET /users/{user_id}
Authorization: Bearer <access_token>

Response:
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "User Name",
  "role": "staff"
}
```

### Update User

```http
PUT /users/me
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "full_name": "Updated Name",
  "email": "newemail@example.com"
}

Response:
{
  "id": "uuid",
  "email": "newemail@example.com",
  "full_name": "Updated Name"
}
```

### Delete User

```http
DELETE /users/{user_id}
Authorization: Bearer <access_token>

Response:
Status 204 No Content
```

## Tenants

### Get Current Tenant

```http
GET /tenants/current
Authorization: Bearer <access_token>

Response:
{
  "id": "uuid",
  "name": "Company Name",
  "slug": "company-name",
  "status": "active",
  "subscription_plan": "professional",
  "ai_model": "gpt-4-turbo-preview",
  "phone_number": "+1234567890",
  "timezone": "America/New_York",
  "max_concurrent_calls": 10
}
```

### Update Current Tenant

```http
PUT /tenants/current
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "Updated Company Name",
  "phone_number": "+1987654321",
  "timezone": "America/Los_Angeles",
  "ai_model": "gpt-4-turbo-preview",
  "max_concurrent_calls": 20
}

Response:
{ ... }
```

## Appointments

### List Appointments

```http
GET /appointments
Authorization: Bearer <access_token>

Query Parameters:
  - skip: 0
  - limit: 100
  - status: optional (pending, confirmed, completed, cancelled, no_show)
  - start_date: optional (ISO 8601)
  - end_date: optional (ISO 8601)

Response:
{
  "total": 10,
  "items": [
    {
      "id": "uuid",
      "customer_name": "John Doe",
      "customer_email": "john@example.com",
      "customer_phone": "+1234567890",
      "title": "Consultation",
      "start_time": "2024-05-10T10:00:00Z",
      "duration_minutes": 30,
      "status": "confirmed",
      "created_at": "2024-05-01T09:00:00Z"
    }
  ]
}
```

### Create Appointment

```http
POST /appointments
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "customer_phone": "+1234567890",
  "title": "Consultation",
  "start_time": "2024-05-10T10:00:00Z",
  "duration_minutes": 30,
  "notes": "Optional notes"
}

Response:
{
  "id": "uuid",
  "customer_name": "John Doe",
  "status": "confirmed",
  "start_time": "2024-05-10T10:00:00Z"
}
```

### Get Appointment

```http
GET /appointments/{appointment_id}
Authorization: Bearer <access_token>

Response:
{ ... }
```

### Reschedule Appointment

```http
POST /appointments/{appointment_id}/reschedule
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "new_start_time": "2024-05-11T14:00:00Z"
}

Response:
{ ... }
```

### Cancel Appointment

```http
POST /appointments/{appointment_id}/cancel
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "reason": "Customer requested cancellation"
}

Response:
Status 200 OK
```

## Calls

### List Calls

```http
GET /calls
Authorization: Bearer <access_token>

Query Parameters:
  - skip: 0
  - limit: 100
  - status: optional (inbound, outbound, missed, answered, escalated)
  - date_from: optional
  - date_to: optional

Response:
{
  "total": 50,
  "items": [
    {
      "id": "uuid",
      "phone_number": "+1234567890",
      "duration_seconds": 180,
      "status": "answered",
      "ai_handled": true,
      "escalated": false,
      "created_at": "2024-05-01T10:30:00Z"
    }
  ]
}
```

### Get Call

```http
GET /calls/{call_id}
Authorization: Bearer <access_token>

Response:
{
  "id": "uuid",
  "phone_number": "+1234567890",
  "duration_seconds": 180,
  "status": "answered",
  "ai_handled": true,
  "sentiment_score": 0.85,
  "transcript": "...",
  "created_at": "2024-05-01T10:30:00Z"
}
```

### Get Call Transcript

```http
GET /calls/{call_id}/transcript
Authorization: Bearer <access_token>

Response:
{
  "call_id": "uuid",
  "transcript": "Customer: Hello...",
  "confidence_score": 0.95,
  "language": "en-US"
}
```

### Get Call Recording

```http
GET /calls/{call_id}/recording
Authorization: Bearer <access_token>

Response:
{
  "call_id": "uuid",
  "recording_url": "https://...",
  "duration_seconds": 180
}
```

### Escalate Call

```http
POST /calls/{call_id}/escalate
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "reason": "Customer requested human agent",
  "assigned_to": "agent-uuid"
}

Response:
Status 200 OK
```

### Call Statistics

```http
GET /calls/stats/summary
Authorization: Bearer <access_token>

Query Parameters:
  - days: 7 (last N days)

Response:
{
  "total_calls": 100,
  "answered_calls": 85,
  "missed_calls": 15,
  "average_duration": 180,
  "escalation_rate": 0.1,
  "ai_handled_rate": 0.9,
  "success_rate": 0.85
}
```

## Business Hours

### List Business Hours

```http
GET /business-hours
Authorization: Bearer <access_token>

Response:
[
  {
    "id": "uuid",
    "day_of_week": 0,
    "is_open": true,
    "opening_time": "09:00",
    "closing_time": "17:00",
    "breaks": [
      {
        "start_time": "12:00",
        "end_time": "13:00"
      }
    ]
  }
]
```

### Create Business Hours

```http
POST /business-hours
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "day_of_week": 0,
  "is_open": true,
  "opening_time": "09:00",
  "closing_time": "17:00",
  "breaks": []
}

Response:
{ ... }
```

### Update Business Hours

```http
PUT /business-hours/{id}
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "opening_time": "08:00",
  "closing_time": "18:00"
}

Response:
{ ... }
```

### Delete Business Hours

```http
DELETE /business-hours/{id}
Authorization: Bearer <access_token>

Response:
Status 204 No Content
```

## Calendar Integration

### List Calendar Integrations

```http
GET /calendar/integrations
Authorization: Bearer <access_token>

Response:
[
  {
    "id": "uuid",
    "provider": "google",
    "email": "admin@example.com",
    "calendar_id": "primary",
    "is_connected": true,
    "last_sync": "2024-05-01T10:00:00Z"
  }
]
```

### Create Calendar Integration

```http
POST /calendar/integrations
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "provider": "google",
  "code": "auth_code_from_oauth"
}

Response:
{
  "id": "uuid",
  "provider": "google",
  "is_connected": true,
  "auth_url": "https://..."
}
```

### Sync Calendar

```http
POST /calendar/integrations/{id}/sync
Authorization: Bearer <access_token>

Response:
{
  "synced_events": 25,
  "last_sync": "2024-05-01T10:30:00Z"
}
```

### Check Availability

```http
GET /calendar/integrations/{id}/availability
Authorization: Bearer <access_token>

Query Parameters:
  - date: 2024-05-10
  - duration_minutes: 30

Response:
{
  "available_slots": [
    {
      "start_time": "2024-05-10T10:00:00Z",
      "end_time": "2024-05-10T10:30:00Z"
    }
  ]
}
```

## Analytics

### Call Analytics

```http
GET /analytics/calls
Authorization: Bearer <access_token>

Query Parameters:
  - days: 7

Response:
{
  "total_calls": 100,
  "answered": 85,
  "missed": 15,
  "average_duration": 180,
  "escalation_rate": 0.1,
  "by_hour": [...],
  "by_day": [...]
}
```

### Appointment Analytics

```http
GET /analytics/appointments
Authorization: Bearer <access_token>

Query Parameters:
  - days: 7

Response:
{
  "total_appointments": 50,
  "confirmed": 45,
  "cancelled": 5,
  "no_shows": 0,
  "confirmation_rate": 0.9,
  "by_status": {...}
}
```

### Usage Metrics

```http
GET /analytics/usage
Authorization: Bearer <access_token>

Response:
{
  "calls_this_month": 500,
  "appointments_this_month": 300,
  "sms_sent": 150,
  "emails_sent": 100,
  "api_calls": 5000
}
```

### Dashboard Summary

```http
GET /analytics/dashboard
Authorization: Bearer <access_token>

Response:
{
  "this_week": {...},
  "this_month": {...},
  "comparison": {...},
  "top_metrics": {...}
}
```

## Telephony

### Handle Incoming Call (Twilio Webhook)

```http
POST /telephony/voice
Content-Type: application/x-www-form-urlencoded

CallSid=CA...
Called=+1234567890
Caller=+1987654321

Response:
<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Say>Welcome to our service. How can I help?</Say>
  <Gather numDigits="1" />
</Response>
```

### Make Outbound Call

```http
POST /telephony/make-call
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "phone_number": "+1987654321",
  "message": "Hello, this is a reminder about your appointment."
}

Response:
{
  "call_sid": "CA...",
  "status": "initiated"
}
```

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message",
  "status_code": 400,
  "error_code": "VALIDATION_ERROR"
}
```

### Common Error Codes

| Code | HTTP | Meaning |
|------|------|---------|
| UNAUTHORIZED | 401 | Missing or invalid token |
| FORBIDDEN | 403 | Insufficient permissions |
| NOT_FOUND | 404 | Resource not found |
| VALIDATION_ERROR | 422 | Invalid request data |
| CONFLICT | 409 | Resource already exists |
| RATE_LIMIT | 429 | Too many requests |
| SERVER_ERROR | 500 | Internal server error |

## Webhooks

### Appointment Reminders

```json
{
  "event": "appointment.reminder",
  "appointment_id": "uuid",
  "customer_email": "customer@example.com",
  "customer_phone": "+1234567890",
  "appointment_time": "2024-05-10T10:00:00Z"
}
```

### Call Completed

```json
{
  "event": "call.completed",
  "call_id": "uuid",
  "phone_number": "+1234567890",
  "duration_seconds": 180,
  "status": "answered"
}
```

## Rate Limiting

API limits: 1000 requests per hour per tenant

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1620000000
```

## API Documentation

- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`

---

For more information, visit [docs](./docs/) or email support@voiceops.com
