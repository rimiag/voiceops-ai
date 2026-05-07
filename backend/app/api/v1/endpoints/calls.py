"""
Call management API endpoints.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User, Call, CallStatus
from app.schemas import CallResponse, CallListResponse, CallTranscriptResponse
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=CallListResponse)
async def list_calls(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    status_filter: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500)
):
    """List calls for tenant"""
    
    query = db.query(Call).filter(Call.tenant_id == current_user.tenant_id)
    
    if status_filter:
        query = query.filter(Call.status == status_filter)
    
    total = query.count()
    calls = query.order_by(Call.started_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "total": total,
        "limit": limit,
        "offset": skip,
        "items": calls
    }


@router.get("/{call_id}", response_model=CallResponse)
async def get_call(
    call_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get call by ID"""
    
    call = db.query(Call).filter(
        Call.id == call_id,
        Call.tenant_id == current_user.tenant_id
    ).first()
    
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Call not found"
        )
    
    return call


@router.get("/{call_id}/transcript", response_model=CallTranscriptResponse)
async def get_call_transcript(
    call_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get call transcript"""
    
    call = db.query(Call).filter(
        Call.id == call_id,
        Call.tenant_id == current_user.tenant_id
    ).first()
    
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Call not found"
        )
    
    if not call.transcript:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transcript not found"
        )
    
    return call.transcript


@router.get("/{call_id}/recording")
async def get_call_recording(
    call_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get call recording URL"""
    
    call = db.query(Call).filter(
        Call.id == call_id,
        Call.tenant_id == current_user.tenant_id
    ).first()
    
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Call not found"
        )
    
    if not call.recording_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recording not available"
        )
    
    return {
        "recording_url": call.recording_url,
        "duration_seconds": call.recording_duration_seconds
    }


@router.post("/{call_id}/escalate")
async def escalate_call(
    call_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Escalate call to human agent"""
    
    call = db.query(Call).filter(
        Call.id == call_id,
        Call.tenant_id == current_user.tenant_id
    ).first()
    
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Call not found"
        )
    
    call.escalated_to_human = True
    call.status = CallStatus.ESCALATED
    db.commit()
    
    logger.info(f"Call {call_id} escalated to human")
    
    return {"message": "Call escalated to human agent"}


@router.get("/stats/summary")
async def get_call_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=365)
):
    """Get call statistics for tenant"""
    
    from datetime import timedelta
    from sqlalchemy import func
    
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
    
    return {
        "total_calls": total_calls,
        "answered_calls": answered_calls,
        "missed_calls": missed_calls,
        "escalated_calls": escalated_calls,
        "average_duration_minutes": round(avg_duration / 60, 2),
        "escalation_rate": round((escalated_calls / total_calls * 100) if total_calls > 0 else 0, 2),
        "success_rate": round((answered_calls / total_calls * 100) if total_calls > 0 else 0, 2)
    }
