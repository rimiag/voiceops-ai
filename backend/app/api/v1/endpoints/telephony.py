"""
Telephony integration endpoints for Twilio webhooks and call handling.
"""

from fastapi import APIRouter, Depends, Request, HTTPException, status
from fastapi.responses import PlainTextResponse
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.models import Call, CallStatus, Tenant
from app.services.telephony.twilio_handler import TwilioHandler
from app.services.ai.agent import AIAgent
import logging
import uuid
from twilio.twiml.voice_response import VoiceResponse

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize Twilio handler
twilio_handler = TwilioHandler(
    account_sid=settings.TWILIO_ACCOUNT_SID,
    auth_token=settings.TWILIO_AUTH_TOKEN
)


@router.post("/voice")
async def handle_incoming_call(request: Request, db: Session = Depends(get_db)):
    """
    Handle incoming Twilio voice call webhook.
    Validate the request and route to AI agent.
    """
    try:
        # Parse Twilio request
        form_data = await request.form()
        
        call_sid = form_data.get("CallSid")
        from_number = form_data.get("From")
        to_number = form_data.get("To")
        account_sid = form_data.get("AccountSid")
        
        logger.info(f"Incoming call - SID: {call_sid}, From: {from_number}, To: {to_number}")
        
        # Verify Twilio request signature
        headers = dict(request.headers)
        if not twilio_handler.verify_request(
            uri=str(request.url),
            post_params=dict(form_data),
            signature=headers.get("X-Twilio-Signature", "")
        ):
            logger.warning(f"Invalid Twilio signature for call {call_sid}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid signature"
            )
        
        # Find tenant by phone number
        tenant = db.query(Tenant).filter(
            Tenant.phone_number == to_number
        ).first()
        
        if not tenant:
            logger.error(f"No tenant found for phone number {to_number}")
            response = VoiceResponse()
            response.say("Sorry, we could not find your organization.")
            return PlainTextResponse(str(response), media_type="application/xml")
        
        # Create call record
        call = Call(
            id=str(uuid.uuid4()),
            tenant_id=tenant.id,
            from_number=from_number,
            to_number=to_number,
            call_direction="inbound",
            status=CallStatus.INCOMING,
            twilio_call_sid=call_sid,
            ai_handled=True,
            started_at=datetime.utcnow()
        )
        db.add(call)
        db.commit()
        
        logger.info(f"Call record created: {call.id}")
        
        # Initialize AI agent for this tenant
        ai_agent = AIAgent(tenant=tenant, call=call, db=db)
        
        # Generate TwiML response for call handling
        response = VoiceResponse()
        
        # Play greeting
        response.say(
            "Hello, thank you for calling. Please hold while I connect you.",
            voice="Alice"
        )
        
        # Start gathering input
        gather = response.gather(
            num_digits=1,
            action=f"{settings.TWILIO_VOICE_URL}/gather",
            method="POST",
            timeout=10
        )
        gather.say("Press 1 to book an appointment, or 2 to speak with someone.")
        
        response.redirect(f"{settings.TWILIO_VOICE_URL}/handle_input")
        
        return PlainTextResponse(str(response), media_type="application/xml")
    
    except Exception as e:
        logger.error(f"Error handling incoming call: {str(e)}", exc_info=True)
        response = VoiceResponse()
        response.say("Sorry, we encountered an error. Please try again later.")
        return PlainTextResponse(str(response), media_type="application/xml")


@router.post("/gather")
async def handle_gather_input(request: Request, db: Session = Depends(get_db)):
    """
    Handle DTMF input from caller.
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        digits = form_data.get("Digits")
        
        logger.info(f"Gather input - SID: {call_sid}, Digits: {digits}")
        
        # Find call record
        call = db.query(Call).filter(Call.twilio_call_sid == call_sid).first()
        if not call:
            response = VoiceResponse()
            response.say("Session expired. Please call again.")
            return PlainTextResponse(str(response), media_type="application/xml")
        
        response = VoiceResponse()
        
        if digits == "1":
            # Book appointment flow
            response.say("Great! Let's book an appointment. What day would you like?")
            gather = response.gather(
                num_digits=2,
                action=f"{settings.TWILIO_VOICE_URL}/appointment_date",
                method="POST",
                timeout=10
            )
            gather.say("Please enter the day (01-31).")
        
        elif digits == "2":
            # Escalate to human
            call.escalated_to_human = True
            call.status = CallStatus.ESCALATED
            db.commit()
            response.say("Connecting you with an agent. Please hold.")
            response.dial(settings.TWILIO_PHONE_NUMBER)
        
        else:
            response.say("Sorry, I didn't understand that. Please try again.")
            response.redirect(f"{settings.TWILIO_VOICE_URL}/voice")
        
        return PlainTextResponse(str(response), media_type="application/xml")
    
    except Exception as e:
        logger.error(f"Error handling gather input: {str(e)}", exc_info=True)
        response = VoiceResponse()
        response.say("Sorry, we encountered an error.")
        return PlainTextResponse(str(response), media_type="application/xml")


@router.post("/status")
async def handle_call_status(request: Request, db: Session = Depends(get_db)):
    """
    Handle call status updates from Twilio.
    Called when call ends.
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        call_status = form_data.get("CallStatus")
        recording_url = form_data.get("RecordingUrl")
        
        logger.info(f"Call status update - SID: {call_sid}, Status: {call_status}")
        
        # Find call record
        call = db.query(Call).filter(Call.twilio_call_sid == call_sid).first()
        if call:
            call.status = CallStatus.ENDED if call_status == "completed" else CallStatus.FAILED
            call.ended_at = datetime.utcnow()
            
            if recording_url:
                call.recording_url = recording_url
            
            # Calculate duration
            if call.ended_at and call.started_at:
                duration = (call.ended_at - call.started_at).total_seconds()
                call.duration_seconds = int(duration)
            
            db.commit()
            logger.info(f"Call {call.id} ended - Duration: {call.duration_seconds}s")
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Error handling call status: {str(e)}", exc_info=True)
        return {"status": "error", "message": str(e)}, status.HTTP_500_INTERNAL_SERVER_ERROR


@router.post("/transcription")
async def handle_call_transcription(request: Request, db: Session = Depends(get_db)):
    """
    Handle transcription callback from Twilio.
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        transcription_text = form_data.get("TranscriptionText")
        
        logger.info(f"Transcription received for call {call_sid}")
        
        # Find call and create transcript
        call = db.query(Call).filter(Call.twilio_call_sid == call_sid).first()
        if call and transcription_text:
            from app.models import CallTranscript
            
            transcript = CallTranscript(
                id=str(uuid.uuid4()),
                call_id=call.id,
                full_transcript=transcription_text,
                language="en"
            )
            db.add(transcript)
            db.commit()
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Error handling transcription: {str(e)}", exc_info=True)
        return {"status": "error"}


@router.get("/test")
async def test_webhook():
    """Test webhook endpoint"""
    return {
        "status": "ok",
        "message": "Telephony webhook is running",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/make-call")
async def make_outbound_call(
    phone_number: str,
    tenant_id: str,
    db: Session = Depends(get_db)
):
    """
    Make an outbound call to a customer.
    """
    try:
        # Find tenant
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found"
            )
        
        # Make outbound call
        call_response = twilio_handler.make_call(
            to_number=phone_number,
            from_number=tenant.phone_number,
            url=settings.TWILIO_VOICE_URL
        )
        
        # Create call record
        call = Call(
            id=str(uuid.uuid4()),
            tenant_id=tenant.id,
            from_number=tenant.phone_number,
            to_number=phone_number,
            call_direction="outbound",
            status=CallStatus.OUTGOING,
            twilio_call_sid=call_response.sid,
            started_at=datetime.utcnow()
        )
        db.add(call)
        db.commit()
        
        logger.info(f"Outbound call initiated: {call.id}")
        
        return {
            "call_id": call.id,
            "twilio_call_sid": call.twilio_call_sid,
            "status": "initiated"
        }
    
    except Exception as e:
        logger.error(f"Error making outbound call: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to make call"
        )
