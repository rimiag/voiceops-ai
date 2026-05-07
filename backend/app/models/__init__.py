"""
Database models for VoiceOps AI platform.
Defines all SQLAlchemy ORM models for tenants, users, calls, appointments, etc.
"""

from datetime import datetime, timedelta
from enum import Enum
from sqlalchemy import (
    Column, String, Integer, DateTime, Boolean, Float, ForeignKey,
    Text, Enum as SQLEnum, Index, UniqueConstraint, JSON, Interval,
    TIMESTAMP
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid

Base = declarative_base()


class TenantStatus(str, Enum):
    """Tenant subscription status"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"
    TRIAL = "trial"


class UserRole(str, Enum):
    """User roles in the system"""
    SUPER_ADMIN = "super_admin"
    TENANT_ADMIN = "tenant_admin"
    STAFF = "staff"
    AGENT = "agent"


class AppointmentStatus(str, Enum):
    """Appointment booking status"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    NO_SHOW = "no_show"
    COMPLETED = "completed"


class CallStatus(str, Enum):
    """Call status"""
    INCOMING = "incoming"
    OUTGOING = "outgoing"
    ANSWERED = "answered"
    MISSED = "missed"
    ENDED = "ended"
    FAILED = "failed"
    ESCALATED = "escalated"


class NotificationChannel(str, Enum):
    """Notification delivery channels"""
    SMS = "sms"
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    PUSH = "push"


class CalendarProvider(str, Enum):
    """Calendar integration providers"""
    GOOGLE = "google"
    OUTLOOK = "outlook"
    INTERNAL = "internal"


class Tenant(Base):
    """Multi-tenant business/organization model"""
    __tablename__ = "tenants"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(255), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(512), nullable=True)
    website_url = Column(String(512), nullable=True)
    
    # Business Information
    industry = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    timezone = Column(String(100), default="America/New_York")
    
    # Subscription & Billing
    status = Column(SQLEnum(TenantStatus), default=TenantStatus.TRIAL)
    subscription_plan = Column(String(50), default="free")  # free, starter, professional, enterprise
    stripe_customer_id = Column(String(255), nullable=True, unique=True)
    trial_ends_at = Column(DateTime, nullable=True)
    subscription_expires_at = Column(DateTime, nullable=True)
    
    # Phone Configuration
    phone_number = Column(String(20), nullable=True, unique=True)
    voice_provider = Column(String(50), default="twilio")  # twilio, vonage, plivo
    
    # AI Configuration
    ai_voice_id = Column(String(255), nullable=True)
    ai_voice_provider = Column(String(50), default="elevenlabs")
    system_prompt = Column(Text, nullable=True)
    
    # Feature Flags
    call_recording_enabled = Column(Boolean, default=True)
    sentiment_analysis_enabled = Column(Boolean, default=True)
    multilingual_enabled = Column(Boolean, default=False)
    live_agent_takeover_enabled = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    calls = relationship("Call", back_populates="tenant", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="tenant", cascade="all, delete-orphan")
    business_hours = relationship("BusinessHours", back_populates="tenant", cascade="all, delete-orphan")
    calendar_integrations = relationship("CalendarIntegration", back_populates="tenant", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_tenant_status", "status"),
        Index("idx_tenant_created_at", "created_at"),
    )


class User(Base):
    """User account model"""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    
    email = Column(String(255), nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=True)
    
    role = Column(SQLEnum(UserRole), default=UserRole.STAFF)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Profile Information
    avatar_url = Column(String(512), nullable=True)
    bio = Column(Text, nullable=True)
    department = Column(String(100), nullable=True)
    
    # Last Activity
    last_login_at = Column(DateTime, nullable=True)
    last_activity_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    calls = relationship("Call", back_populates="assigned_user")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_tenant_email"),
        Index("idx_user_role", "role"),
        Index("idx_user_active", "is_active"),
    )


class Appointment(Base):
    """Appointment booking model"""
    __tablename__ = "appointments"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Customer Information
    customer_name = Column(String(255), nullable=False)
    customer_email = Column(String(255), nullable=False, index=True)
    customer_phone = Column(String(20), nullable=False)
    
    # Appointment Details
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    service_type = Column(String(100), nullable=True)
    duration_minutes = Column(Integer, default=30)
    
    # Scheduling
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False)
    timezone = Column(String(100), nullable=True)
    
    # Status
    status = Column(SQLEnum(AppointmentStatus), default=AppointmentStatus.PENDING, index=True)
    notes = Column(Text, nullable=True)
    
    # Call Recording
    call_id = Column(String, ForeignKey("calls.id"), nullable=True)
    
    # Confirmation
    confirmation_sent_at = Column(DateTime, nullable=True)
    confirmation_channel = Column(SQLEnum(NotificationChannel), nullable=True)
    
    # Rescheduling
    original_appointment_id = Column(String, nullable=True)
    rescheduled_at = Column(DateTime, nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="appointments")
    call = relationship("Call", back_populates="appointment")
    
    __table_args__ = (
        Index("idx_appointment_status", "status"),
        Index("idx_appointment_customer_phone", "customer_phone"),
        Index("idx_appointment_start_time", "start_time"),
    )


class Call(Base):
    """Call record model"""
    __tablename__ = "calls"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    assigned_user_id = Column(String, ForeignKey("users.id"), nullable=True)
    
    # Call Information
    from_number = Column(String(20), nullable=False)
    to_number = Column(String(20), nullable=False)
    call_direction = Column(String(20), nullable=False)  # inbound, outbound
    
    # Call Status
    status = Column(SQLEnum(CallStatus), default=CallStatus.INCOMING, index=True)
    duration_seconds = Column(Integer, default=0)
    
    # Call Details
    twilio_call_sid = Column(String(255), nullable=True, unique=True)
    recording_url = Column(String(512), nullable=True)
    recording_duration_seconds = Column(Integer, nullable=True)
    
    # AI Processing
    ai_handled = Column(Boolean, default=True)
    escalated_to_human = Column(Boolean, default=False)
    escalation_reason = Column(Text, nullable=True)
    
    # Sentiment Analysis
    sentiment_score = Column(Float, nullable=True)  # -1 to 1
    sentiment_label = Column(String(50), nullable=True)  # positive, negative, neutral
    
    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    ended_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="calls")
    assigned_user = relationship("User", back_populates="calls")
    transcript = relationship("CallTranscript", back_populates="call", uselist=False, cascade="all, delete-orphan")
    appointment = relationship("Appointment", back_populates="call")
    
    __table_args__ = (
        Index("idx_call_status", "status"),
        Index("idx_call_started_at", "started_at"),
    )


class CallTranscript(Base):
    """Call transcription model"""
    __tablename__ = "call_transcripts"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    call_id = Column(String, ForeignKey("calls.id"), nullable=False, unique=True, index=True)
    
    # Transcript Content
    full_transcript = Column(Text, nullable=False)
    ai_summary = Column(Text, nullable=True)
    
    # Metadata
    language = Column(String(10), default="en")
    confidence_score = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    call = relationship("Call", back_populates="transcript")


class BusinessHours(Base):
    """Business operating hours model"""
    __tablename__ = "business_hours"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Day of week (0=Monday, 6=Sunday)
    day_of_week = Column(Integer, nullable=False)
    
    # Operating Hours
    is_open = Column(Boolean, default=True)
    opening_time = Column(String(10), nullable=True)  # HH:MM format
    closing_time = Column(String(10), nullable=True)  # HH:MM format
    
    # Break times (optional)
    break_start_time = Column(String(10), nullable=True)
    break_end_time = Column(String(10), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="business_hours")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "day_of_week", name="uq_tenant_day"),
    )


class CalendarIntegration(Base):
    """Calendar service integration model"""
    __tablename__ = "calendar_integrations"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Provider Details
    provider = Column(SQLEnum(CalendarProvider), nullable=False)
    is_active = Column(Boolean, default=True)
    
    # OAuth Credentials (encrypted in real implementation)
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    
    # Calendar Metadata
    calendar_id = Column(String(255), nullable=True)
    calendar_name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    
    # Sync Settings
    sync_enabled = Column(Boolean, default=True)
    last_synced_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="calendar_integrations")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", name="uq_tenant_provider"),
    )


class NotificationLog(Base):
    """Notification delivery log"""
    __tablename__ = "notification_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    appointment_id = Column(String, ForeignKey("appointments.id"), nullable=True, index=True)
    
    # Notification Details
    recipient_email = Column(String(255), nullable=True)
    recipient_phone = Column(String(20), nullable=True)
    channel = Column(SQLEnum(NotificationChannel), nullable=False)
    
    # Content
    subject = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)
    
    # Status
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    delivery_status = Column(String(50), nullable=True)  # delivered, failed, bounced
    error_message = Column(Text, nullable=True)
    
    # External Reference
    provider_message_id = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_notification_status", "is_sent"),
        Index("idx_notification_channel", "channel"),
    )


class AuditLog(Base):
    """Audit trail for compliance and monitoring"""
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    
    # Action Details
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(255), nullable=False)
    
    # Changes
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    
    # Context
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(512), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index("idx_audit_tenant_date", "tenant_id", "created_at"),
        Index("idx_audit_user_date", "user_id", "created_at"),
    )


class UsageMetrics(Base):
    """Track usage metrics for billing and analytics"""
    __tablename__ = "usage_metrics"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Time Period
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    
    # Metrics
    total_calls = Column(Integer, default=0)
    total_call_duration_minutes = Column(Integer, default=0)
    total_appointments_booked = Column(Integer, default=0)
    failed_calls = Column(Integer, default=0)
    escalated_calls = Column(Integer, default=0)
    sms_sent = Column(Integer, default=0)
    emails_sent = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "date", name="uq_tenant_date_metrics"),
        Index("idx_usage_tenant_date", "tenant_id", "date"),
    )
