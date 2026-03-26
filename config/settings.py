"""
Configuration and Settings for VisionAssist Communication Module
Stores contacts, configuration parameters, and system settings
"""

# ============================================================================
# CONTACT DIRECTORY
# ============================================================================
# Format: "name": "+91XXXXXXXXXX" (Indian format example)
# Modify these numbers with actual contact information

CONTACTS = {
    "father": "+91XXXXXXXXXX",
    "mother": "+91XXXXXXXXXX",
    "guardian": "+91XXXXXXXXXX",
    "emergency": "+919876543210",  # Emergency contact number
    "hospital": "+911234567890",
    "police": "+100",
    "ambulance": "+102",
}


# ============================================================================
# GSM CONFIGURATION
# ============================================================================

GSM_CONFIG = {
    # UART Serial Port (Raspberry Pi 5)
    "port": "/dev/serial0",  # RPI GPIO serial port
    "baudrate": 9600,         # Standard GSM module baud rate
    "timeout": 2,             # Read timeout in seconds
    
    # Command timing (milliseconds)
    "command_delay": 0.5,     # Delay between AT commands
    "response_timeout": 3,    # Timeout waiting for GSM response
    "call_timeout": 30,       # Maximum call duration (seconds)
}


# ============================================================================
# SPEECH RECOGNITION SETTINGS
# ============================================================================

SPEECH_CONFIG = {
    "language": "en-in",           # Indian English
    "timeout": 10,                 # Listen timeout (seconds)
    "ambient_noise_duration": 0.5, # Noise calibration duration
    "speech_rate": 150,            # Words per minute
    "volume": 0.9,                 # Volume level (0.0-1.0)
}


# ============================================================================
# INTENT KEYWORDS
# ============================================================================

INTENT_KEYWORDS = {
    "CALL": ["call", "phone", "dial", "ring"],
    "SMS": ["message", "sms", "send", "text"],
    "EMERGENCY": ["emergency", "help", "urgent", "sos", "danger"],
    "HANGUP": ["hangup", "stop", "end", "disconnect", "bye"],
}


# ============================================================================
# SYSTEM MESSAGES
# ============================================================================

MESSAGES = {
    # Confirmation messages
    "calling": "Calling {contact}",
    "sending_sms": "Sending message to {contact}",
    "emergency_activated": "Emergency activated. Sending alert.",
    "message_sent": "Message sent successfully",
    "call_ended": "Call ended",
    
    # Error messages
    "contact_not_found": "Sorry, contact {contact} not found",
    "gsm_not_available": "GSM module is not available",
    "speech_error": "Sorry, I did not understand",
    "no_input": "No input received",
    "invalid_contact": "Invalid contact",
    
    # Confirmation prompts
    "confirm_call": "Say yes to call {contact}, or no to cancel",
    "ask_message": "What message should I send?",
    "ask_contact": "Who do you want to call or message?",
}


# ============================================================================
# ERROR CODES
# ============================================================================

ERROR_CODES = {
    "SUCCESS": 0,
    "SPEECH_ERROR": 1,
    "CONTACT_NOT_FOUND": 2,
    "GSM_NOT_AVAILABLE": 3,
    "GSM_ERROR": 4,
    "CALL_FAILED": 5,
    "SMS_FAILED": 6,
    "TIMEOUT": 7,
    "INVALID_INPUT": 8,
}


# ============================================================================
# DEBUG MODE
# ============================================================================

DEBUG = False  # Set to True for verbose logging

# ============================================================================
# FEATURE FLAGS
# ============================================================================

FEATURES = {
    "voice_confirmation": True,     # Ask confirmation before calling
    "retry_on_failure": True,       # Retry failed operations
    "auto_hangup": True,            # Auto-disconnect after timeout
    "emergency_broadcast": True,    # Send SMS to multiple contacts during emergency
}
