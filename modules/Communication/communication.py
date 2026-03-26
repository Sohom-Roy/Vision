"""
Communication Module for VisionAssist
Main orchestrator for voice-controlled calling and SMS functionality
Integrates speech recognition, GSM, and contact management
"""

import logging
import time
import re
from typing import Optional, Dict, Tuple
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.speech import speak, listen_command, ask_user
from hardware.gsm_module import GSMModule
from config.settings import (
    CONTACTS, GSM_CONFIG, SPEECH_CONFIG, INTENT_KEYWORDS,
    MESSAGES, ERROR_CODES, FEATURES, DEBUG
)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CommunicationModule:
    """
    Main Communication Module for VisionAssist
    Provides voice-controlled calling and SMS functionality
    """
    
    def __init__(self, test_mode: bool = False):
        """
        Initialize Communication Module
        
        Args:
            test_mode: If True, skips actual GSM communication (for testing)
        """
        self.test_mode = test_mode
        self.gsm = None
        self.is_in_call = False
        self.last_contact = None
        
        self._initialize_gsm()
    
    
    def _initialize_gsm(self):
        """Initialize GSM module connection"""
        if self.test_mode:
            logger.info("Running in TEST MODE - GSM communication disabled")
            return
        
        try:
            self.gsm = GSMModule(
                port=GSM_CONFIG['port'],
                baudrate=GSM_CONFIG['baudrate'],
                timeout=GSM_CONFIG['timeout']
            )
            
            if not self.gsm.is_connected:
                logger.warning("GSM Module initialization failed - will continue with limited functionality")
                speak(MESSAGES['gsm_not_available'])
                self.gsm = None
            else:
                logger.info("GSM Module initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing GSM Module: {e}")
            self.gsm = None
    
    
    def _detect_intent(self, text: str) -> Optional[str]:
        """
        Detect user intent from recognized text
        
        Args:
            text: Recognized user speech
        
        Returns:
            Intent type: 'CALL', 'SMS', 'EMERGENCY', 'HANGUP', or None
        """
        text_lower = text.lower()
        
        # Check for emergency first (highest priority)
        for keyword in INTENT_KEYWORDS['EMERGENCY']:
            if keyword in text_lower:
                logger.info("EMERGENCY intent detected")
                return 'EMERGENCY'
        
        # Check for hangup
        for keyword in INTENT_KEYWORDS['HANGUP']:
            if keyword in text_lower:
                logger.info("HANGUP intent detected")
                return 'HANGUP'
        
        # Check for SMS
        for keyword in INTENT_KEYWORDS['SMS']:
            if keyword in text_lower:
                logger.info("SMS intent detected")
                return 'SMS'
        
        # Check for CALL (default)
        for keyword in INTENT_KEYWORDS['CALL']:
            if keyword in text_lower:
                logger.info("CALL intent detected")
                return 'CALL'
        
        logger.warning(f"No intent detected from: {text}")
        return None
    
    
    def _extract_contact(self, text: str) -> Optional[str]:
        """
        Extract contact name from text
        
        Args:
            text: User text containing contact reference
        
        Returns:
            Contact name if found, None otherwise
        """
        text_lower = text.lower()
        
        # Search for contact names in the text
        for contact_name in CONTACTS.keys():
            if contact_name.lower() in text_lower:
                logger.info(f"Contact extracted: {contact_name}")
                return contact_name
        
        logger.warning(f"No contact found in: {text}")
        return None
    
    
    def _get_contact_number(self, contact_name: str) -> Optional[str]:
        """
        Get phone number for a contact
        
        Args:
            contact_name: Name of contact
        
        Returns:
            Phone number if found, None otherwise
        """
        contact_lower = contact_name.lower()
        
        for name, number in CONTACTS.items():
            if name.lower() == contact_lower:
                return number
        
        return None
    
    
    def _handle_call(self, contact_name: str) -> bool:
        """
        Handle phone call
        
        Args:
            contact_name: Name of contact to call
        
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"CALL handler: {contact_name}")
        
        # Get contact number
        contact_number = self._get_contact_number(contact_name)
        if not contact_number:
            error_msg = MESSAGES['contact_not_found'].format(contact=contact_name)
            logger.error(error_msg)
            speak(error_msg)
            return False
        
        # Voice confirmation (if enabled)
        if FEATURES['voice_confirmation']:
            confirm_msg = MESSAGES['confirm_call'].format(contact=contact_name)
            speak(confirm_msg)
            
            # Get confirmation
            confirmation = listen_command(timeout=5)
            if 'yes' not in confirmation.lower() and 'ok' not in confirmation.lower():
                speak("Call cancelled")
                return False
        
        # Announcement
        call_msg = MESSAGES['calling'].format(contact=contact_name)
        speak(call_msg)
        logger.info(call_msg)
        
        # Make the call
        if self.test_mode:
            logger.info(f"[TEST MODE] Would call: {contact_number}")
            self.is_in_call = True
            self.last_contact = contact_name
            time.sleep(2)  # Simulate call
            return True
        
        if not self.gsm:
            logger.error("GSM Module not available")
            speak(MESSAGES['gsm_not_available'])
            return False
        
        # Actual call
        success = self.gsm.make_call(contact_number)
        
        if success:
            self.is_in_call = True
            self.last_contact = contact_name
            logger.info(f"Call established with {contact_name}")
        else:
            error_msg = f"Failed to call {contact_name}"
            logger.error(error_msg)
            speak(error_msg)
        
        return success
    
    
    def _handle_sms(self, contact_name: str) -> bool:
        """
        Handle SMS message
        
        Args:
            contact_name: Name of contact to message
        
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"SMS handler: {contact_name}")
        
        # Get contact number
        contact_number = self._get_contact_number(contact_name)
        if not contact_number:
            error_msg = MESSAGES['contact_not_found'].format(contact=contact_name)
            logger.error(error_msg)
            speak(error_msg)
            return False
        
        # Ask for message content
        speak(MESSAGES['ask_message'])
        message = listen_command(timeout=15)
        
        if not message:
            speak(MESSAGES['no_input'])
            return False
        
        # Limit message length
        if len(message) > 160:
            message = message[:160]
            speak("Message truncated to 160 characters")
            logger.warning("Message exceeded 160 characters, truncated")
        
        # Announcement
        send_msg = MESSAGES['sending_sms'].format(contact=contact_name)
        speak(send_msg)
        logger.info(send_msg)
        
        # Send SMS
        if self.test_mode:
            logger.info(f"[TEST MODE] Would send SMS to {contact_number}: {message}")
            return True
        
        if not self.gsm:
            logger.error("GSM Module not available")
            speak(MESSAGES['gsm_not_available'])
            return False
        
        # Actual SMS
        success = self.gsm.send_sms(contact_number, message)
        
        if success:
            speak(MESSAGES['message_sent'])
            logger.info(f"SMS sent to {contact_name}")
        else:
            error_msg = f"Failed to send message to {contact_name}"
            logger.error(error_msg)
            speak(error_msg)
        
        return success
    
    
    def _handle_emergency(self) -> bool:
        """
        Handle emergency communication
        Sends SMS and makes call to guardian/emergency contact
        
        Returns:
            True if emergency protocol activated, False otherwise
        """
        logger.critical("EMERGENCY HANDLER ACTIVATED")
        
        speak(MESSAGES['emergency_activated'])
        
        # Get guardian contact
        guardian_number = self._get_contact_number('guardian')
        if not guardian_number:
            guardian_number = self._get_contact_number('emergency')
        
        if not guardian_number:
            error_msg = "No emergency contact configured"
            logger.error(error_msg)
            speak(error_msg)
            return False
        
        emergency_message = "Emergency! VisionAssist user may need help. Location data pending."
        
        # Send SMS to guardian
        if self.test_mode:
            logger.info(f"[TEST MODE] Emergency SMS to {guardian_number}: {emergency_message}")
            logger.info(f"[TEST MODE] Emergency call to {guardian_number}")
            return True
        
        if not self.gsm:
            logger.error("GSM Module not available for emergency")
            speak(MESSAGES['gsm_not_available'])
            return False
        
        # Send SMS
        sms_success = self.gsm.send_sms(guardian_number, emergency_message)
        logger.info(f"Emergency SMS result: {sms_success}")
        
        # Make call
        call_success = self.gsm.make_call(guardian_number)
        logger.info(f"Emergency call result: {call_success}")
        self.is_in_call = call_success
        
        speak("Emergency protocol activated. Alert sent to guardian.")
        
        return sms_success or call_success
    
    
    def _handle_hangup(self) -> bool:
        """
        Handle call termination
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("HANGUP handler")
        
        if not self.is_in_call:
            speak("No active call to end")
            return False
        
        if self.test_mode:
            self.is_in_call = False
            speak(MESSAGES['call_ended'])
            return True
        
        if not self.gsm:
            logger.error("GSM Module not available")
            return False
        
        success = self.gsm.hang_call()
        
        if success:
            self.is_in_call = False
            speak(MESSAGES['call_ended'])
            logger.info("Call terminated")
        
        return success
    
    
    def process_command(self, user_input: str = None) -> bool:
        """
        Main command processor
        Detects intent and routes to appropriate handler
        
        Args:
            user_input: If None, captures voice input; otherwise uses provided text
        
        Returns:
            True if command processed successfully
        """
        # Capture voice input if not provided
        if user_input is None:
            speak("Listening for your command")
            user_input = listen_command(timeout=SPEECH_CONFIG['timeout'])
        
        if not user_input:
            logger.warning("No input received")
            speak(MESSAGES['no_input'])
            return False
        
        logger.info(f"Processing command: {user_input}")
        
        # Detect intent
        intent = self._detect_intent(user_input)
        
        if not intent:
            speak(MESSAGES['speech_error'])
            logger.warning(f"Could not determine intent from: {user_input}")
            return False
        
        # Handle HANGUP separately
        if intent == 'HANGUP':
            return self._handle_hangup()
        
        # Handle EMERGENCY separately
        if intent == 'EMERGENCY':
            return self._handle_emergency()
        
        # Extract contact for CALL and SMS
        contact = self._extract_contact(user_input)
        if not contact:
            speak(MESSAGES['contact_not_found'].format(contact="unknown"))
            logger.warning("No contact extracted from input")
            return False
        
        # Route to handler
        if intent == 'CALL':
            return self._handle_call(contact)
        elif intent == 'SMS':
            return self._handle_sms(contact)
        else:
            logger.error(f"Unknown intent: {intent}")
            return False
    
    
    def respond_to_voice(self) -> bool:
        """
        Start listening for voice commands
        (Main loop - blocks until command is processed)
        
        Returns:
            True if command succeeded, False otherwise
        """
        try:
            return self.process_command()
        except KeyboardInterrupt:
            logger.info("User interrupted")
            speak("System stopped")
            return False
        except Exception as e:
            logger.error(f"Unexpected error in voice loop: {e}")
            speak("An error occurred")
            return False
    
    
    def get_status(self) -> Dict:
        """
        Get current system status
        
        Returns:
            Dictionary with status information
        """
        status = {
            'gsm_connected': self.gsm.is_connected if self.gsm else False,
            'in_call': self.is_in_call,
            'last_contact': self.last_contact,
            'test_mode': self.test_mode,
            'contacts_count': len(CONTACTS),
        }
        
        if self.gsm and self.gsm.is_connected:
            status['signal_strength'] = self.gsm.get_signal_strength()
            status['battery_level'] = self.gsm.get_battery_level()
        
        return status
    
    
    def shutdown(self):
        """Clean shutdown of communication module"""
        logger.info("Shutting down Communication Module")
        
        if self.is_in_call:
            self._handle_hangup()
        
        if self.gsm:
            self.gsm.disconnect()
        
        logger.info("Communication Module shutdown complete")
    
    
    def __del__(self):
        """Cleanup on object destruction"""
        try:
            self.shutdown()
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# ============================================================================
# Module-level convenience functions
# ============================================================================

_module_instance = None


def initialize(test_mode: bool = False) -> CommunicationModule:
    """Initialize the communication module"""
    global _module_instance
    _module_instance = CommunicationModule(test_mode=test_mode)
    return _module_instance


def get_instance() -> CommunicationModule:
    """Get the current module instance"""
    global _module_instance
    if _module_instance is None:
        _module_instance = CommunicationModule()
    return _module_instance


def process(user_input: str = None) -> bool:
    """Process a voice command"""
    return get_instance().process_command(user_input)


def listen_and_process() -> bool:
    """Listen for voice input and process command"""
    return get_instance().respond_to_voice()


def get_status() -> Dict:
    """Get current system status"""
    return get_instance().get_status()


def shutdown():
    """Shutdown the communication module"""
    global _module_instance
    if _module_instance:
        _module_instance.shutdown()
        _module_instance = None
