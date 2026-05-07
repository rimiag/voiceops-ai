"""
Appointment management API endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, Appointment, AppointmentStatus, NotificationChannel
from app.schemas import (
    AppointmentResponse, AppointmentCreateRequest, AppointmentUpdateRequest,
    AppointmentRescheduleRequest, AppointmentCancelRequest
)
import logging
import uuid

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=list[AppointmentResponse])
async def list_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    status_filter: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """List appointments for tenant"""
    
    query = db.query(Appointment).filter(
        Appointment.tenant_id == current_user.tenant_id
    )
    
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    
    appointments = query.order_by(
        Appointment.start_time.desc()
    ).offset(skip).limit(limit).all()
    
    return appointments


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment_data: AppointmentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create new appointment"""
    
    # Check for conflicts
    existing = db.query(Appointment).filter(
        Appointment.tenant_id == current_user.tenant_id,
        Appointment.start_time <= appointment_data.start_time,
        Appointment.end_time > appointment_data.start_time,
        Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING])
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Time slot not available"
        )
    
    end_time = datetime.fromisoformat(
        appointment_data.start_time.isoformat()
    ).replace(hour=appointment_data.start_time.hour, minute=appointment_data.start_time.minute)
    
    # Calculate end time
    from datetime import timedelta
    end_time = appointment_data.start_time + timedelta(
        minutes=appointment_data.duration_minutes
    )
    
    appointment = Appointment(
        id=str(uuid.uuid4()),
        tenant_id=current_user.tenant_id,
        customer_name=appointment_data.customer_name,
        customer_email=appointment_data.customer_email,
        customer_phone=appointment_data.customer_phone,
        title=appointment_data.title,
        description=appointment_data.description,
        service_type=appointment_data.service_type,
        duration_minutes=appointment_data.duration_minutes,
        start_time=appointment_data.start_time,
        end_time=end_time,
        timezone=appointment_data.timezone,
        status=AppointmentStatus.PENDING
    )
    
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    
    logger.info(f"Appointment {appointment.id} created")
    
    return appointment


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get appointment by ID"""
    
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.tenant_id == current_user.tenant_id
    ).first()
    
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )
    
    return appointment


@router.put("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: str,
    update_data: AppointmentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update appointment"""
    
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.tenant_id == current_user.tenant_id
    ).first()
    
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )
    
    if appointment.status == AppointmentStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update cancelled appointment"
        )
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(appointment, key, value)
    
    db.commit()
    db.refresh(appointment)
    
    return appointment


@router.post("/{appointment_id}/reschedule", response_model=AppointmentResponse)
async def reschedule_appointment(
    appointment_id: str,
    reschedule_data: AppointmentRescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Reschedule appointment"""
    
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.tenant_id == current_user.tenant_id
    ).first()
    
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )
    
    if appointment.status == AppointmentStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot reschedule cancelled appointment"
        )
    
    # Store original appointment ID
    appointment.original_appointment_id = appointment.id
    appointment.rescheduled_at = datetime.utcnow()
    appointment.start_time = reschedule_data.new_start_time
    
    from datetime import timedelta
    appointment.end_time = reschedule_data.new_start_time + timedelta(
        minutes=appointment.duration_minutes
    )
    
    db.commit()
    db.refresh(appointment)
    
    logger.info(f"Appointment {appointment.id} rescheduled")
    
    return appointment


@router.post("/{appointment_id}/cancel")
async def cancel_appointment(
    appointment_id: str,
    cancel_data: AppointmentCancelRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel appointment"""
    
    appointment = db.query(Appointment).filter(
        Appointment.id == appointment_id,
        Appointment.tenant_id == current_user.tenant_id
    ).first()
    
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found"
        )
    
    if appointment.status == AppointmentStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Appointment already cancelled"
        )
    
    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancellation_reason = cancel_data.reason
    appointment.cancelled_at = datetime.utcnow()
    
    db.commit()
    db.refresh(appointment)
    
    logger.info(f"Appointment {appointment.id} cancelled")
    
    return {"message": "Appointment cancelled successfully", "appointment": appointment}
