"""
Business hours management API endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models import User, BusinessHours, UserRole
from app.schemas import BusinessHoursResponse, BusinessHoursCreateRequest
import logging
import uuid

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=list[BusinessHoursResponse])
async def get_business_hours(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get business hours for tenant"""
    
    hours = db.query(BusinessHours).filter(
        BusinessHours.tenant_id == current_user.tenant_id
    ).order_by(BusinessHours.day_of_week).all()
    
    return hours


@router.post("", response_model=BusinessHoursResponse, status_code=status.HTTP_201_CREATED)
async def create_business_hours(
    hours_data: BusinessHoursCreateRequest,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Create business hours"""
    
    # Check if already exists for this day
    existing = db.query(BusinessHours).filter(
        BusinessHours.tenant_id == current_user.tenant_id,
        BusinessHours.day_of_week == hours_data.day_of_week
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Business hours already exist for day {hours_data.day_of_week}"
        )
    
    business_hours = BusinessHours(
        id=str(uuid.uuid4()),
        tenant_id=current_user.tenant_id,
        day_of_week=hours_data.day_of_week,
        is_open=hours_data.is_open,
        opening_time=hours_data.opening_time,
        closing_time=hours_data.closing_time,
        break_start_time=hours_data.break_start_time,
        break_end_time=hours_data.break_end_time
    )
    
    db.add(business_hours)
    db.commit()
    db.refresh(business_hours)
    
    return business_hours


@router.put("/{hours_id}", response_model=BusinessHoursResponse)
async def update_business_hours(
    hours_id: str,
    hours_data: BusinessHoursCreateRequest,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Update business hours"""
    
    business_hours = db.query(BusinessHours).filter(
        BusinessHours.id == hours_id,
        BusinessHours.tenant_id == current_user.tenant_id
    ).first()
    
    if not business_hours:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business hours not found"
        )
    
    business_hours.is_open = hours_data.is_open
    business_hours.opening_time = hours_data.opening_time
    business_hours.closing_time = hours_data.closing_time
    business_hours.break_start_time = hours_data.break_start_time
    business_hours.break_end_time = hours_data.break_end_time
    
    db.commit()
    db.refresh(business_hours)
    
    return business_hours


@router.delete("/{hours_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_business_hours(
    hours_id: str,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Delete business hours"""
    
    business_hours = db.query(BusinessHours).filter(
        BusinessHours.id == hours_id,
        BusinessHours.tenant_id == current_user.tenant_id
    ).first()
    
    if not business_hours:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business hours not found"
        )
    
    db.delete(business_hours)
    db.commit()
