# VoiceOps AI - Testing Strategy

## Testing Overview

VoiceOps AI implements a comprehensive testing strategy covering unit, integration, and end-to-end testing.

## Test Structure

```
backend/tests/
├── conftest.py                    # Pytest fixtures
├── test_auth.py                   # Authentication tests
├── test_appointments.py           # Appointment CRUD
├── test_calls.py                  # Call handling
├── test_ai_agent.py              # AI logic
├── test_notifications.py         # Notification service
├── test_telephony.py             # Twilio integration
└── test_integrations/
    ├── test_calendar_sync.py     # Calendar integration
    └── test_payment.py           # Payment processing

frontend/__tests__/
├── components/                    # Component tests
├── pages/                         # Page tests
├── lib/                          # Utility tests
└── e2e/                          # End-to-end tests
```

## Unit Tests

### Backend

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_appointments.py

# Run with coverage
pytest --cov=app --cov-report=html

# Run in watch mode
pytest-watch

# Run specific test
pytest tests/test_appointments.py::test_create_appointment
```

### Frontend

```bash
# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run in watch mode
npm test -- --watch

# Run specific test
npm test -- components/AppointmentForm
```

## Integration Tests

```bash
# Start test database
docker run -d -e POSTGRES_PASSWORD=testpass postgres:15

# Run integration tests
pytest -m integration

# Test external API mocking
pytest --mock-external-apis
```

## End-to-End Tests

```bash
# Start services
docker-compose -f infra/docker/docker-compose.yml up

# Run E2E tests
cypress run

# Run in headed mode
cypress open
```

## Test Examples

### Appointment Creation Test

```python
def test_create_appointment(client, authenticated_user, db_session):
    """Test creating a new appointment"""
    
    appointment_data = {
        "customer_name": "John Doe",
        "customer_email": "john@example.com",
        "customer_phone": "+1234567890",
        "title": "Consultation",
        "start_time": "2024-05-10T10:00:00Z",
        "duration_minutes": 30
    }
    
    response = client.post(
        "/api/v1/appointments",
        json=appointment_data,
        headers={"Authorization": f"Bearer {authenticated_user['token']}"}
    )
    
    assert response.status_code == 201
    assert response.json()["customer_name"] == "John Doe"
    
    # Verify in database
    appointment = db_session.query(Appointment).first()
    assert appointment.customer_email == "john@example.com"
```

### AI Intent Detection Test

```python
def test_detect_booking_intent():
    """Test booking intent detection"""
    
    agent = AIAgent(tenant=mock_tenant, call=mock_call, db=mock_db)
    
    message = "I want to book an appointment for tomorrow"
    intent = agent.detect_intent(message)
    
    assert intent == "BOOKING"
```

### Frontend Component Test

```javascript
import { render, screen, fireEvent } from '@testing-library/react';
import AppointmentForm from '@/components/AppointmentForm';

test('submits appointment form', async () => {
  const onSubmit = jest.fn();
  render(<AppointmentForm onSubmit={onSubmit} />);
  
  fireEvent.change(screen.getByLabelText(/name/i), {
    target: { value: 'John Doe' }
  });
  
  fireEvent.click(screen.getByText(/submit/i));
  
  expect(onSubmit).toHaveBeenCalledWith(
    expect.objectContaining({ name: 'John Doe' })
  );
});
```

## CI/CD Testing

Tests run automatically on:
- Every pull request
- Every push to main/develop
- Nightly at 2 AM

## Test Coverage Targets

- **Backend**: > 80%
- **Frontend**: > 75%
- **Critical Paths**: > 95%

## Performance Testing

```bash
# Load testing with locust
locust -f tests/load_tests.py -u 1000 -r 50

# Stress testing
k6 run tests/stress_test.js
```

## Security Testing

```bash
# OWASP ZAP scanning
zaproxy -cmd -quickurl https://localhost:8000 -quickout zap_results.html

# Dependency vulnerabilities
pip-audit -r backend/requirements.txt
npm audit
```

## Accessibility Testing

```bash
# Automated accessibility checks
npm run test:a11y

# Manual WCAG 2.1 AA compliance
```

## Testing Checklist

Before deployment:
- [ ] All unit tests passing
- [ ] Integration tests passing
- [ ] E2E tests passing
- [ ] Coverage > 80%
- [ ] No security vulnerabilities
- [ ] Performance tests pass
- [ ] Accessibility tests pass
- [ ] API documentation updated
