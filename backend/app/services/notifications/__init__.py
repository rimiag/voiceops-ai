"""
Notification service for sending SMS, Email, and WhatsApp messages.
"""

import logging
from typing import Optional, List
from enum import Enum
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from twilio.rest import Client
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


class NotificationChannel(Enum):
    """Notification channels"""
    SMS = "sms"
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class NotificationService:
    """Service for sending notifications"""
    
    def __init__(
        self,
        twilio_account_sid: str,
        twilio_auth_token: str,
        sendgrid_api_key: str,
        sendgrid_from_email: str,
        whatsapp_token: Optional[str] = None
    ):
        """
        Initialize notification service.
        
        Args:
            twilio_account_sid: Twilio account SID
            twilio_auth_token: Twilio auth token
            sendgrid_api_key: SendGrid API key
            sendgrid_from_email: SendGrid from email
            whatsapp_token: WhatsApp Business token
        """
        self.twilio_client = Client(twilio_account_sid, twilio_auth_token)
        self.sendgrid_client = SendGridAPIClient(sendgrid_api_key)
        self.sendgrid_from_email = sendgrid_from_email
        self.whatsapp_token = whatsapp_token
    
    def send_sms(self, to_number: str, message: str, from_number: str) -> bool:
        """
        Send SMS message.
        
        Args:
            to_number: Recipient phone number
            message: Message text
            from_number: Sender phone number
        
        Returns:
            True if sent successfully
        """
        try:
            self.twilio_client.messages.create(
                body=message,
                from_=from_number,
                to=to_number
            )
            logger.info(f"SMS sent to {to_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to send SMS: {str(e)}")
            return False
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ) -> bool:
        """
        Send email via SendGrid.
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body: Email body (plain text)
            html_body: Email body (HTML)
        
        Returns:
            True if sent successfully
        """
        try:
            message = Mail(
                from_email=self.sendgrid_from_email,
                to_emails=to_email,
                subject=subject,
                plain_text_content=body,
                html_content=html_body or body
            )
            
            self.sendgrid_client.send(message)
            logger.info(f"Email sent to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    def send_whatsapp(self, to_number: str, message: str, from_number: str) -> bool:
        """
        Send WhatsApp message.
        
        Args:
            to_number: Recipient phone number
            message: Message text
            from_number: Sender phone number
        
        Returns:
            True if sent successfully
        """
        try:
            # WhatsApp messages via Twilio
            self.twilio_client.messages.create(
                body=message,
                from_=f"whatsapp:{from_number}",
                to=f"whatsapp:{to_number}"
            )
            logger.info(f"WhatsApp message sent to {to_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {str(e)}")
            return False
    
    def send_appointment_confirmation(
        self,
        appointment,
        channels: List[NotificationChannel],
        from_number: Optional[str] = None
    ) -> dict:
        """
        Send appointment confirmation notification.
        
        Args:
            appointment: Appointment object
            channels: List of channels to send to
            from_number: Phone number for SMS/WhatsApp
        
        Returns:
            Dictionary with results for each channel
        """
        results = {}
        
        # Build confirmation message
        email_subject = f"Appointment Confirmation - {appointment.title}"
        email_body = f"""
        Hello {appointment.customer_name},
        
        Your appointment has been confirmed!
        
        Date: {appointment.start_time.strftime("%B %d, %Y")}
        Time: {appointment.start_time.strftime("%I:%M %p")}
        Duration: {appointment.duration_minutes} minutes
        Service: {appointment.service_type or appointment.title}
        
        If you need to reschedule or cancel, please reply to this email or call us.
        
        Thank you!
        """
        
        sms_message = f"Appointment confirmed for {appointment.start_time.strftime('%b %d at %I:%M %p')}. Reply HELP for options."
        
        # Send via each channel
        for channel in channels:
            if channel == NotificationChannel.EMAIL:
                results["email"] = self.send_email(
                    to_email=appointment.customer_email,
                    subject=email_subject,
                    body=email_body
                )
            
            elif channel == NotificationChannel.SMS:
                results["sms"] = self.send_sms(
                    to_number=appointment.customer_phone,
                    message=sms_message,
                    from_number=from_number
                )
            
            elif channel == NotificationChannel.WHATSAPP:
                results["whatsapp"] = self.send_whatsapp(
                    to_number=appointment.customer_phone,
                    message=sms_message,
                    from_number=from_number
                )
        
        logger.info(f"Appointment confirmation sent: {results}")
        return results
    
    def send_appointment_reminder(
        self,
        appointment,
        hours_before: int = 24
    ) -> bool:
        """
        Send appointment reminder.
        
        Args:
            appointment: Appointment object
            hours_before: Send reminder N hours before appointment
        
        Returns:
            True if sent successfully
        """
        try:
            reminder_message = f"""
            Reminder: You have an appointment tomorrow at {appointment.start_time.strftime("%I:%M %p")} 
            for {appointment.title}. Please arrive 5 minutes early.
            """
            
            return self.send_sms(
                to_number=appointment.customer_phone,
                message=reminder_message,
                from_number="TwilioFromNumber"  # Would be configured
            )
        except Exception as e:
            logger.error(f"Failed to send reminder: {str(e)}")
            return False
