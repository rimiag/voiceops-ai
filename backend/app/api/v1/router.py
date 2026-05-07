"""
API v1 router configuration.
Aggregates all v1 API endpoints.
"""

from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    users,
    tenants,
    appointments,
    calls,
    business_hours,
    calendar,
    analytics,
    telephony
)

# Create main router
api_router = APIRouter(prefix="/api/v1")

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenants"])
api_router.include_router(appointments.router, prefix="/appointments", tags=["Appointments"])
api_router.include_router(calls.router, prefix="/calls", tags=["Calls"])
api_router.include_router(business_hours.router, prefix="/business-hours", tags=["Business Hours"])
api_router.include_router(calendar.router, prefix="/calendar", tags=["Calendar"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(telephony.router, prefix="/telephony", tags=["Telephony"])
