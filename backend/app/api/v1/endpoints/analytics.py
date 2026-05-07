"""
Analytics and reporting API endpoints.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, Call, Appointment, UsageMetrics
from app.schemas import UsageMetricsResponse, CallAnalyticsResponse
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/calls")
async def get_call_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365)
):
    """Get call analytics"""
    
    from app.models import CallStatus
    
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    calls = db.query(Call).filter(
        Call.tenant_id == current_user.tenant_id,
        Call.started_at >= date_threshold
    ).all()
    
    total_calls = len(calls)
    answered_calls = len([c for c in calls if c.status == CallStatus.ANSWERED])
    missed_calls = len([c for c in calls if c.status == CallStatus.MISSED])
    escalated_calls = len([c for c in calls if c.escalated_to_human])
    
    total_duration = sum([c.duration_seconds for c in calls]) if calls else 0
    avg_duration = total_duration / total_calls if total_calls > 0 else 0
    
    # Find peak hour
    peak_hour = None
    if calls:
        hours = {}
        for call in calls:
            hour = call.started_at.hour
            hours[hour] = hours.get(hour, 0) + 1
        peak_hour = max(hours, key=hours.get) if hours else None
    
    return {
        "total_calls": total_calls,
        "answered_calls": answered_calls,
        "missed_calls": missed_calls,
        "average_duration_minutes": round(avg_duration / 60, 2),
        "escalation_rate": round((escalated_calls / total_calls * 100) if total_calls > 0 else 0, 2),
        "success_rate": round((answered_calls / total_calls * 100) if total_calls > 0 else 0, 2),
        "peak_hour": peak_hour
    }


@router.get("/appointments")
async def get_appointment_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365)
):
    """Get appointment analytics"""
    
    from app.models import AppointmentStatus
    
    date_threshold = datetime.utcnow() - timedelta(days=days)
    
    appointments = db.query(Appointment).filter(
        Appointment.tenant_id == current_user.tenant_id,
        Appointment.created_at >= date_threshold
    ).all()
    
    total = len(appointments)
    confirmed = len([a for a in appointments if a.status == AppointmentStatus.CONFIRMED])
    pending = len([a for a in appointments if a.status == AppointmentStatus.PENDING])
    cancelled = len([a for a in appointments if a.status == AppointmentStatus.CANCELLED])
    no_show = len([a for a in appointments if a.status == AppointmentStatus.NO_SHOW])
    
    return {
        "total_appointments": total,
        "confirmed": confirmed,
        "pending": pending,
        "cancelled": cancelled,
        "no_show": no_show,
        "confirmation_rate": round((confirmed / total * 100) if total > 0 else 0, 2),
        "no_show_rate": round((no_show / confirmed * 100) if confirmed > 0 else 0, 2)
    }


@router.get("/usage")
async def get_usage_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365)
):
    """Get usage metrics"""
    
    date_threshold = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    
    metrics = db.query(UsageMetrics).filter(
        UsageMetrics.tenant_id == current_user.tenant_id,
        UsageMetrics.date >= date_threshold
    ).order_by(UsageMetrics.date.desc()).all()
    
    return {
        "period_days": days,
        "metrics": metrics
    }


@router.get("/dashboard")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get dashboard summary statistics"""
    
    # Get stats for last 7 days
    date_threshold = datetime.utcnow() - timedelta(days=7)
    
    calls = db.query(Call).filter(
        Call.tenant_id == current_user.tenant_id,
        Call.started_at >= date_threshold
    ).all()
    
    appointments = db.query(Appointment).filter(
        Appointment.tenant_id == current_user.tenant_id,
        Appointment.created_at >= date_threshold
    ).all()
    
    return {
        "period": "last_7_days",
        "calls": {
            "total": len(calls),
            "today": len([c for c in calls if c.started_at.date() == datetime.utcnow().date()])
        },
        "appointments": {
            "total": len(appointments),
            "confirmed": len([a for a in appointments if a.status == "confirmed"]),
            "pending": len([a for a in appointments if a.status == "pending"])
        },
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/revenue")
async def get_revenue_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    months: int = Query(12, ge=1, le=60)
):
    """Get revenue analytics based on usage"""
    
    date_threshold = datetime.utcnow() - timedelta(days=months * 30)
    
    metrics = db.query(UsageMetrics).filter(
        UsageMetrics.tenant_id == current_user.tenant_id,
        UsageMetrics.created_at >= date_threshold
    ).order_by(UsageMetrics.date).all()
    
    # Calculate estimated revenue based on usage
    # This is a placeholder - actual pricing would be more complex
    revenue_data = []
    for metric in metrics:
        estimated_cost = (
            (metric.total_calls * 0.50) +  # $0.50 per call
            (metric.sms_sent * 0.01) +  # $0.01 per SMS
            (metric.emails_sent * 0.001)  # $0.001 per email
        )
        revenue_data.append({
            "date": metric.date,
            "estimated_revenue": round(estimated_cost, 2)
        })
    
    return {
        "period_months": months,
        "revenue_data": revenue_data,
        "total_revenue": round(sum([r["estimated_revenue"] for r in revenue_data]), 2)
    }
