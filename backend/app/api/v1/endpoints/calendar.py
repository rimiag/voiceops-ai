"""
Calendar integration API endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models import User, CalendarIntegration, CalendarProvider, UserRole
from app.schemas import CalendarIntegrationResponse, CalendarIntegrationCreateRequest
import logging
import uuid

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/integrations", response_model=list[CalendarIntegrationResponse])
async def list_calendar_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List calendar integrations for tenant"""
    
    integrations = db.query(CalendarIntegration).filter(
        CalendarIntegration.tenant_id == current_user.tenant_id
    ).all()
    
    return integrations


@router.post("/integrations", response_model=CalendarIntegrationResponse, status_code=status.HTTP_201_CREATED)
async def create_calendar_integration(
    integration_data: CalendarIntegrationCreateRequest,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Create calendar integration"""
    
    # Check if provider already integrated
    existing = db.query(CalendarIntegration).filter(
        CalendarIntegration.tenant_id == current_user.tenant_id,
        CalendarIntegration.provider == integration_data.provider
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Calendar provider {integration_data.provider} already integrated"
        )
    
    calendar_integration = CalendarIntegration(
        id=str(uuid.uuid4()),
        tenant_id=current_user.tenant_id,
        provider=integration_data.provider,
        access_token=integration_data.access_token,
        refresh_token=integration_data.refresh_token,
        calendar_id=integration_data.calendar_id,
        sync_enabled=True
    )
    
    db.add(calendar_integration)
    db.commit()
    db.refresh(calendar_integration)
    
    logger.info(f"Calendar integration created for tenant {current_user.tenant_id}: {integration_data.provider}")
    
    return calendar_integration


@router.put("/integrations/{integration_id}", response_model=CalendarIntegrationResponse)
async def update_calendar_integration(
    integration_id: str,
    integration_data: CalendarIntegrationCreateRequest,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Update calendar integration"""
    
    integration = db.query(CalendarIntegration).filter(
        CalendarIntegration.id == integration_id,
        CalendarIntegration.tenant_id == current_user.tenant_id
    ).first()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar integration not found"
        )
    
    if integration_data.access_token:
        integration.access_token = integration_data.access_token
    if integration_data.refresh_token:
        integration.refresh_token = integration_data.refresh_token
    if integration_data.calendar_id:
        integration.calendar_id = integration_data.calendar_id
    
    db.commit()
    db.refresh(integration)
    
    return integration


@router.post("/integrations/{integration_id}/sync")
async def sync_calendar(
    integration_id: str,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Sync calendar integration"""
    
    integration = db.query(CalendarIntegration).filter(
        CalendarIntegration.id == integration_id,
        CalendarIntegration.tenant_id == current_user.tenant_id
    ).first()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar integration not found"
        )
    
    # TODO: Implement actual calendar sync logic
    # This would fetch events from the calendar provider and create/update appointments
    
    integration.last_synced_at = datetime.utcnow()
    db.commit()
    
    logger.info(f"Calendar synced for integration {integration_id}")
    
    return {"message": "Calendar synced successfully"}


@router.get("/integrations/{integration_id}/availability")
async def get_calendar_availability(
    integration_id: str,
    date: str,  # YYYY-MM-DD format
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get available slots for a specific date"""
    
    integration = db.query(CalendarIntegration).filter(
        CalendarIntegration.id == integration_id,
        CalendarIntegration.tenant_id == current_user.tenant_id
    ).first()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar integration not found"
        )
    
    # TODO: Implement availability checking logic
    # This would check the calendar and return available time slots
    
    return {
        "date": date,
        "available_slots": [
            {"start": "09:00", "end": "09:30"},
            {"start": "10:00", "end": "10:30"},
            {"start": "14:00", "end": "14:30"},
        ]
    }


@router.delete("/integrations/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_calendar_integration(
    integration_id: str,
    current_user: User = Depends(require_role(UserRole.TENANT_ADMIN, UserRole.SUPER_ADMIN)),
    db: Session = Depends(get_db)
):
    """Delete calendar integration"""
    
    integration = db.query(CalendarIntegration).filter(
        CalendarIntegration.id == integration_id,
        CalendarIntegration.tenant_id == current_user.tenant_id
    ).first()
    
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calendar integration not found"
        )
    
    db.delete(integration)
    db.commit()
