"""
Core configuration management for VoiceOps AI platform.
Handles all environment variables and application settings using Pydantic.
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # ========== Application Configuration ==========
    PROJECT_NAME: str = "VoiceOps AI"
    PROJECT_VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI Voice Receptionist SaaS Platform"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"
    
    # ========== Server Configuration ==========
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    
    # ========== Database Configuration ==========
    DATABASE_URL: str = "postgresql://voiceops:password@localhost:5432/voiceops_db"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40
    SQLALCHEMY_ECHO: bool = False
    
    # ========== Redis Configuration ==========
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 3600
    
    # ========== Security Configuration ==========
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"
    
    # ========== OpenAI Configuration ==========
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_MAX_TOKENS: int = 2048
    OPENAI_TEMPERATURE: float = 0.7
    
    # ========== Twilio Configuration ==========
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    TWILIO_VOICE_URL: str = ""
    
    # ========== Speech-to-Text Configuration ==========
    DEEPGRAM_API_KEY: str = ""
    DEEPGRAM_MODEL: str = "nova-2"
    
    # ========== Text-to-Speech Configuration ==========
    ELEVENLABS_API_KEY: str = ""
    ELEVENLABS_VOICE_ID: str = "21m00Tcm4TlvDq8ikWAM"
    ELEVENLABS_MODEL_ID: str = "eleven_monolingual_v1"
    
    # ========== SendGrid Configuration ==========
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "noreply@voiceops.com"
    
    # ========== WhatsApp Business Configuration ==========
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = ""
    WHATSAPP_BUSINESS_PHONE_ID: str = ""
    WHATSAPP_BUSINESS_TOKEN: str = ""
    WHATSAPP_BUSINESS_ENABLED: bool = False
    
    # ========== Google Calendar Configuration ==========
    GOOGLE_CALENDAR_CREDENTIALS_JSON: str = "path/to/google-credentials.json"
    GOOGLE_CALENDAR_ENABLED: bool = True
    
    # ========== Microsoft Outlook Configuration ==========
    OUTLOOK_CLIENT_ID: str = ""
    OUTLOOK_CLIENT_SECRET: str = ""
    OUTLOOK_ENABLED: bool = False
    
    # ========== AWS Configuration ==========
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str = "voiceops-recordings"
    AWS_S3_PREFIX: str = "call-recordings/"
    
    # ========== Celery Configuration ==========
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    
    # ========== Monitoring Configuration ==========
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "development"
    LOG_FILE_PATH: str = "logs/voiceops.log"
    PROMETHEUS_ENABLED: bool = True
    PROMETHEUS_PORT: int = 9090
    
    # ========== Stripe Configuration ==========
    STRIPE_API_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    
    # ========== Business Configuration ==========
    DEFAULT_BUSINESS_HOURS_START: str = "09:00"
    DEFAULT_BUSINESS_HOURS_END: str = "18:00"
    DEFAULT_TIMEZONE: str = "America/New_York"
    DEFAULT_APPOINTMENT_DURATION_MINUTES: int = 30
    
    # ========== AI Agent Configuration ==========
    AI_AGENT_SYSTEM_PROMPT: str = """You are a professional AI receptionist for a service-based business.
Your role is to:
1. Answer calls with a friendly greeting
2. Understand customer needs and intents
3. Check calendar availability
4. Book, reschedule, or cancel appointments
5. Send confirmations
6. Escalate to humans when needed
Maintain natural conversation flow and ask clarifying questions when needed."""
    AI_AGENT_TEMPERATURE: float = 0.7
    AI_AGENT_MAX_CALL_DURATION_MINUTES: int = 15
    AI_AGENT_SILENCE_TIMEOUT_SECONDS: int = 5
    
    # ========== Feature Flags ==========
    ENABLE_VOICE_CLONING: bool = False
    ENABLE_SENTIMENT_ANALYSIS: bool = True
    ENABLE_CRM_INTEGRATION: bool = False
    ENABLE_MULTI_LANGUAGE: bool = True
    ENABLE_CALL_RECORDING: bool = True
    ENABLE_LIVE_AGENT_TAKEOVER: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.ENVIRONMENT == "production"
    
    @property
    def sqlalchemy_database_url(self) -> str:
        """Return the database URL for SQLAlchemy"""
        return self.DATABASE_URL


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Global settings instance
settings = get_settings()
