"""
Pydantic schemas for API request/response validation.
Defines data models for all API endpoints.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from enum import Enum


# ============================================================================
# Authentication Schemas
# ============================================================================

class LoginRequest(BaseModel):
    """User login request"""
    email: EmailStr
    password: str = Field(..., min_length=8)


class LoginResponse(BaseModel):
    """User login response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class TokenRefreshRequest(BaseModel):
    """Token refresh request"""
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    """Token refresh response"""
    access_token: str
    token_type: str = "bearer"


# ============================================================================
# User Schemas
# ============================================================================

class UserCreateRequest(BaseModel):
    """Create new user request"""
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    phone_number: Optional[str] = None
    role: str = "staff"


class UserUpdateRequest(BaseModel):
    """Update user request"""
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(BaseModel):
    """User response"""
    id: str
    email: str
    full_name: Optional[str]
    phone_number: Optional[str]
    role: str
    is_active: bool
    avatar_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Tenant Schemas
# ============================================================================

class TenantCreateRequest(BaseModel):
    """Create tenant request"""
    name: str = Field(..., min_length=3, max_length=255)
    slug: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    timezone: str = "America/New_York"
    phone_number: Optional[str] = None


class TenantUpdateRequest(BaseModel):
    """Update tenant request"""
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    website_url: Optional[str] = None
    timezone: Optional[str] = None
    ai_voice_id: Optional[str] = None
    system_prompt: Optional[str] = None


class TenantResponse(BaseModel):
    """Tenant response"""
    id: str
    name: str
    slug: str
    description: Optional[str]
    phone_number: Optional[str]
    status: str
    subscription_plan: str
    timezone: str
    call_recording_enabled: bool
    sentiment_analysis_enabled: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Appointment Schemas
# ============================================================================

class AppointmentCreateRequest(BaseModel):
    """Create appointment request"""
    customer_name: str
    customer_email: EmailStr
    customer_phone: str
    title: str
    service_type: Optional[str] = None
    description: Optional[str] = None
    start_time: datetime
    duration_minutes: int = 30
    timezone: Optional[str] = None


class AppointmentUpdateRequest(BaseModel):
    """Update appointment request"""
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    notes: Optional[str] = None


class AppointmentRescheduleRequest(BaseModel):
    """Reschedule appointment request"""
    new_start_time: datetime
    reason: Optional[str] = None


class AppointmentCancelRequest(BaseModel):
    """Cancel appointment request"""
    reason: str


class AppointmentResponse(BaseModel):
    """Appointment response"""
    id: str
    customer_name: str
    customer_email: str
    customer_phone: str
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    status: str
    notes: Optional[str]
    confirmation_sent_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Call Schemas
# ============================================================================

class CallCreateRequest(BaseModel):
    """Create call record request"""
    from_number: str
    to_number: str
    call_direction: str  # inbound, outbound
    twilio_call_sid: Optional[str] = None


class CallResponse(BaseModel):
    """Call response"""
    id: str
    from_number: str
    to_number: str
    status: str
    duration_seconds: int
    ai_handled: bool
    escalated_to_human: bool
    started_at: datetime
    ended_at: Optional[datetime]
    recording_url: Optional[str]
    sentiment_label: Optional[str]
    
    class Config:
        from_attributes = True


class CallListResponse(BaseModel):
    """Call list response"""
    total: int
    limit: int
    offset: int
    items: List[CallResponse]


# ============================================================================
# Call Transcript Schemas
# ============================================================================

class CallTranscriptResponse(BaseModel):
    """Call transcript response"""
    id: str
    call_id: str
    full_transcript: str
    ai_summary: Optional[str]
    language: str
    confidence_score: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Business Hours Schemas
# ============================================================================

class BusinessHoursCreateRequest(BaseModel):
    """Create business hours request"""
    day_of_week: int = Field(..., ge=0, le=6)  # 0=Monday, 6=Sunday
    is_open: bool = True
    opening_time: Optional[str] = None  # HH:MM format
    closing_time: Optional[str] = None
    break_start_time: Optional[str] = None
    break_end_time: Optional[str] = None


class BusinessHoursResponse(BaseModel):
    """Business hours response"""
    id: str
    day_of_week: int
    is_open: bool
    opening_time: Optional[str]
    closing_time: Optional[str]
    break_start_time: Optional[str]
    break_end_time: Optional[str]
    
    class Config:
        from_attributes = True


# ============================================================================
# Calendar Integration Schemas
# ============================================================================

class CalendarIntegrationCreateRequest(BaseModel):
    """Create calendar integration request"""
    provider: str  # google, outlook
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    calendar_id: Optional[str] = None


class CalendarIntegrationResponse(BaseModel):
    """Calendar integration response"""
    id: str
    provider: str
    is_active: bool
    calendar_name: Optional[str]
    email: Optional[str]
    sync_enabled: bool
    last_synced_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============================================================================
# Analytics & Metrics Schemas
# ============================================================================

class UsageMetricsResponse(BaseModel):
    """Usage metrics response"""
    date: str
    total_calls: int
    total_call_duration_minutes: int
    total_appointments_booked: int
    failed_calls: int
    escalated_calls: int
    sms_sent: int
    emails_sent: int


class CallAnalyticsResponse(BaseModel):
    """Call analytics response"""
    total_calls: int
    answered_calls: int
    missed_calls: int
    average_duration_minutes: float
    escalation_rate: float
    success_rate: float
    peak_hour: Optional[int]


# ============================================================================
# Error Response Schema
# ============================================================================

class ErrorResponse(BaseModel):
    """Error response"""
    status_code: int
    message: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Update forward references
UserResponse.model_rebuild()
LoginResponse.model_rebuild()
