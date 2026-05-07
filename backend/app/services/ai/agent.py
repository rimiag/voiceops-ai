"""
AI Agent service for handling conversational logic.
"""

import logging
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.config import settings
import openai

logger = logging.getLogger(__name__)


class AIAgent:
    """AI Agent for handling customer conversations"""
    
    def __init__(self, tenant, call, db: Session):
        """
        Initialize AI agent.
        
        Args:
            tenant: Tenant object
            call: Call object
            db: Database session
        """
        self.tenant = tenant
        self.call = call
        self.db = db
        self.conversation_history = []
        
        # Initialize OpenAI client
        openai.api_key = settings.OPENAI_API_KEY
    
    def process_user_input(self, user_message: str) -> str:
        """
        Process user message and generate AI response.
        
        Args:
            user_message: User's spoken/typed message
        
        Returns:
            AI agent's response
        """
        try:
            # Add user message to conversation history
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
            
            # Build system prompt
            system_prompt = self.tenant.system_prompt or settings.AI_AGENT_SYSTEM_PROMPT
            
            # Call OpenAI API
            response = openai.ChatCompletion.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *self.conversation_history
                ],
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=settings.OPENAI_MAX_TOKENS,
                timeout=10
            )
            
            # Extract response
            assistant_message = response.choices[0].message.content
            
            # Add to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
            logger.info(f"AI response generated for call {self.call.id}")
            
            return assistant_message
        
        except Exception as e:
            logger.error(f"Error processing user input: {str(e)}")
            return "Sorry, I encountered an error. Could you please repeat that?"
    
    def detect_intent(self, user_message: str) -> str:
        """
        Detect user intent from message.
        
        Args:
            user_message: User's message
        
        Returns:
            Detected intent (booking, reschedule, cancel, etc)
        """
        try:
            # Use GPT to detect intent
            intent_prompt = f"""
            Analyze this customer message and determine their intent.
            Possible intents: BOOKING, RESCHEDULE, CANCEL, INQUIRY, ESCALATE, OTHER
            
            Customer message: "{user_message}"
            
            Return only the intent keyword.
            """
            
            response = openai.ChatCompletion.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an intent detection AI. Return only the intent keyword."},
                    {"role": "user", "content": intent_prompt}
                ],
                temperature=0.3,
                max_tokens=50
            )
            
            intent = response.choices[0].message.content.strip().upper()
            logger.info(f"Detected intent: {intent} for message: {user_message}")
            
            return intent
        
        except Exception as e:
            logger.error(f"Error detecting intent: {str(e)}")
            return "OTHER"
    
    def extract_appointment_info(self, user_message: str) -> dict:
        """
        Extract appointment information from user message.
        
        Args:
            user_message: User's message
        
        Returns:
            Dictionary with extracted info
        """
        try:
            extraction_prompt = f"""
            Extract appointment information from this customer message.
            Return a JSON object with these fields (if found):
            - preferred_date
            - preferred_time
            - service_type
            - duration_minutes
            - notes
            
            Customer message: "{user_message}"
            
            Return only valid JSON, nothing else.
            """
            
            response = openai.ChatCompletion.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an information extraction AI. Return only valid JSON."},
                    {"role": "user", "content": extraction_prompt}
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            logger.info(f"Extracted appointment info: {result}")
            
            return result
        
        except Exception as e:
            logger.error(f"Error extracting appointment info: {str(e)}")
            return {}
    
    def handle_booking_flow(self, user_message: str) -> dict:
        """
        Handle appointment booking flow.
        
        Args:
            user_message: User's message
        
        Returns:
            Booking result with appointment details
        """
        try:
            # Extract information
            info = self.extract_appointment_info(user_message)
            
            # Check calendar availability
            # This would integrate with calendar service
            
            # Create appointment
            from app.models import Appointment
            import uuid
            
            appointment = Appointment(
                id=str(uuid.uuid4()),
                tenant_id=self.tenant.id,
                customer_phone=self.call.from_number,
                customer_name="Customer",  # Would be extracted from conversation
                customer_email="",  # Would be extracted from conversation
                title=info.get("service_type", "Appointment"),
                start_time=datetime.utcnow(),  # Would be parsed from user input
                duration_minutes=info.get("duration_minutes", 30)
            )
            
            self.db.add(appointment)
            self.db.commit()
            
            logger.info(f"Appointment booked: {appointment.id}")
            
            return {
                "success": True,
                "appointment_id": appointment.id,
                "message": f"Your appointment has been confirmed."
            }
        
        except Exception as e:
            logger.error(f"Error handling booking flow: {str(e)}")
            return {
                "success": False,
                "message": "Sorry, I couldn't complete the booking. Let me transfer you to an agent."
            }
    
    def handle_escalation(self, reason: Optional[str] = None):
        """
        Handle call escalation to human agent.
        
        Args:
            reason: Reason for escalation
        """
        self.call.escalated_to_human = True
        self.call.escalation_reason = reason
        self.db.commit()
        logger.info(f"Call {self.call.id} escalated. Reason: {reason}")
    
    def get_conversation_summary(self) -> str:
        """
        Generate a summary of the conversation.
        
        Returns:
            Summary text
        """
        try:
            if not self.conversation_history:
                return "No conversation history"
            
            summary_prompt = "Summarize this customer service conversation in 2-3 sentences."
            
            response = openai.ChatCompletion.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a conversation summarizer."},
                    *self.conversation_history,
                    {"role": "user", "content": summary_prompt}
                ],
                temperature=0.5,
                max_tokens=200
            )
            
            summary = response.choices[0].message.content
            logger.info(f"Conversation summary: {summary}")
            
            return summary
        
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            return "Unable to generate summary"
