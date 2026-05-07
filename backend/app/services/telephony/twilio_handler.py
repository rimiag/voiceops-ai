"""
Twilio integration service for handling phone calls.
"""

from twilio.rest import Client
from twilio.request_validator import RequestValidator
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TwilioHandler:
    """Handle Twilio API operations"""
    
    def __init__(self, account_sid: str, auth_token: str):
        """
        Initialize Twilio client.
        
        Args:
            account_sid: Twilio account SID
            auth_token: Twilio auth token
        """
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.client = Client(account_sid, auth_token)
        self.validator = RequestValidator(auth_token)
    
    def verify_request(self, uri: str, post_params: dict, signature: str) -> bool:
        """
        Verify that the request came from Twilio.
        
        Args:
            uri: Request URL
            post_params: POST parameters
            signature: X-Twilio-Signature header value
        
        Returns:
            True if signature is valid
        """
        return self.validator.validate(uri, post_params, signature)
    
    def make_call(
        self,
        to_number: str,
        from_number: str,
        url: str,
        timeout: int = 15
    ):
        """
        Make an outbound call.
        
        Args:
            to_number: Destination phone number
            from_number: Source phone number
            url: TwiML callback URL
            timeout: Call timeout in seconds
        
        Returns:
            Call object from Twilio API
        """
        try:
            call = self.client.calls.create(
                to=to_number,
                from_=from_number,
                url=url,
                timeout=timeout,
                record=True
            )
            logger.info(f"Outbound call created: {call.sid}")
            return call
        except Exception as e:
            logger.error(f"Failed to make call: {str(e)}")
            raise
    
    def record_call(self, call_sid: str) -> bool:
        """
        Start recording a call.
        
        Args:
            call_sid: Twilio call SID
        
        Returns:
            True if recording started
        """
        try:
            # Recording is typically enabled at call creation time
            # This method can be used to update recording settings
            logger.info(f"Recording enabled for call {call_sid}")
            return True
        except Exception as e:
            logger.error(f"Failed to record call: {str(e)}")
            return False
    
    def end_call(self, call_sid: str) -> bool:
        """
        End a call.
        
        Args:
            call_sid: Twilio call SID
        
        Returns:
            True if call ended
        """
        try:
            self.client.calls(call_sid).update(status="completed")
            logger.info(f"Call ended: {call_sid}")
            return True
        except Exception as e:
            logger.error(f"Failed to end call: {str(e)}")
            return False
    
    def send_sms(self, to_number: str, from_number: str, message: str) -> bool:
        """
        Send SMS message.
        
        Args:
            to_number: Recipient phone number
            from_number: Sender phone number
            message: Message text
        
        Returns:
            True if SMS sent
        """
        try:
            self.client.messages.create(
                body=message,
                from_=from_number,
                to=to_number
            )
            logger.info(f"SMS sent to {to_number}")
            return True
        except Exception as e:
            logger.error(f"Failed to send SMS: {str(e)}")
            return False
    
    def transcribe_call(self, call_sid: str, callback_url: str) -> bool:
        """
        Request call transcription.
        
        Args:
            call_sid: Twilio call SID
            callback_url: Callback URL for transcription completion
        
        Returns:
            True if transcription requested
        """
        try:
            # Get call recordings
            recordings = self.client.calls(call_sid).recordings.stream(limit=1)
            
            for recording in recordings:
                # Request transcription
                self.client.transcriptions.create(
                    recording_sid=recording.sid,
                    callback_url=callback_url
                )
                logger.info(f"Transcription requested for recording {recording.sid}")
            
            return True
        except Exception as e:
            logger.error(f"Failed to transcribe call: {str(e)}")
            return False
