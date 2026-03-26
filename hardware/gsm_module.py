"""
GSM Module for VisionAssist
Handles UART serial communication with GSM module (SIM800L/SIM900A)
Designed for Raspberry Pi 5 embedded operations
"""

import serial
import time
import logging
from typing import bool, str, Tuple
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class GSMModule:
    """
    GSM Module handler for call and SMS operations
    Uses UART serial communication with standard AT commands
    """
    
    def __init__(self, port: str = '/dev/serial0', baudrate: int = 9600, timeout: int = 2):
        """
        Initialize GSM module connection
        
        Args:
            port: Serial port (e.g., '/dev/serial0' for RPi, 'COM3' for Windows)
            baudrate: Baud rate (typically 9600)
            timeout: Read timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_connection = None
        self.is_connected = False
        self.command_delay = 0.5  # Delay between commands
        
        # Try to connect
        self._connect()
    
    
    def _connect(self) -> bool:
        """
        Establish serial connection with GSM module
        
        Returns:
            True if connected successfully, False otherwise
        """
        try:
            self.serial_connection = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                xonxoff=False,
                rtscts=False,
                write_timeout=None
            )
            time.sleep(1)  # Wait for module to initialize
            
            # Test connection with AT command
            response = self.send_command("AT")
            if "OK" in response:
                self.is_connected = True
                logger.info("GSM Module connected successfully")
                return True
            else:
                logger.warning("GSM Module AT response failed")
                return False
                
        except FileNotFoundError:
            logger.error(f"Serial port {self.port} not found (might be running on non-RPi system)")
            self.is_connected = False
            return False
        except serial.SerialException as e:
            logger.error(f"Serial connection error: {e}")
            self.is_connected = False
            return False
        except Exception as e:
            logger.error(f"Unexpected error during GSM connection: {e}")
            self.is_connected = False
            return False
    
    
    def send_command(self, command: str, wait_time: float = 1) -> str:
        """
        Send AT command to GSM module and get response
        
        Args:
            command: AT command to send (e.g., 'AT', 'ATD+91XXXXXXXXXX;')
            wait_time: Time to wait for response (seconds)
        
        Returns:
            Response string from GSM module
        """
        if not self.is_connected:
            logger.error("GSM Module not connected")
            return ""
        
        try:
            # Clear buffer
            if self.serial_connection.in_waiting:
                self.serial_connection.flushInput()
            
            # Send command with carriage return
            self.serial_connection.write((command + '\r').encode())
            logger.info(f"Sent: {command}")
            
            # Wait for response
            time.sleep(wait_time)
            
            # Read response
            response = ""
            while self.serial_connection.in_waiting:
                response += self.serial_connection.read(1).decode('utf-8', errors='ignore')
            
            logger.info(f"Response: {response.strip()}")
            time.sleep(self.command_delay)
            return response
            
        except Exception as e:
            logger.error(f"Error sending command: {e}")
            return ""
    
    
    def make_call(self, phone_number: str) -> bool:
        """
        Initiate a phone call
        
        Args:
            phone_number: Phone number to call (format: +91XXXXXXXXXX)
        
        Returns:
            True if call initiated, False otherwise
        """
        if not self.is_connected:
            logger.error("GSM Module not connected")
            return False
        
        try:
            # Format: ATD<number>;
            command = f"ATD{phone_number};"
            response = self.send_command(command, wait_time=2)
            
            if "OK" in response or "CALL" in response:
                logger.info(f"Call initiated to {phone_number}")
                return True
            else:
                logger.error(f"Call failed for {phone_number}")
                return False
                
        except Exception as e:
            logger.error(f"Exception in make_call: {e}")
            return False
    
    
    def hang_call(self) -> bool:
        """
        Terminate the current call
        
        Returns:
            True if hangup successful, False otherwise
        """
        if not self.is_connected:
            logger.error("GSM Module not connected")
            return False
        
        try:
            response = self.send_command("ATH", wait_time=1)
            if "OK" in response:
                logger.info("Call terminated")
                return True
            else:
                logger.error("Hangup failed")
                return False
                
        except Exception as e:
            logger.error(f"Exception in hang_call: {e}")
            return False
    
    
    def send_sms(self, phone_number: str, message: str) -> bool:
        """
        Send SMS message
        
        Args:
            phone_number: Recipient phone number
            message: Message text (max 160 characters)
        
        Returns:
            True if SMS sent successfully, False otherwise
        """
        if not self.is_connected:
            logger.error("GSM Module not connected")
            return False
        
        try:
            # Step 1: Set SMS to text mode
            response = self.send_command("AT+CMGF=1", wait_time=1)
            if "OK" not in response:
                logger.error("Failed to set SMS text mode")
                return False
            
            time.sleep(self.command_delay)
            
            # Step 2: Set recipient
            command = f'AT+CMGS="{phone_number}"'
            response = self.send_command(command, wait_time=1)
            
            if ">" not in response:
                logger.error("Failed to enter SMS message mode")
                return False
            
            time.sleep(self.command_delay)
            
            # Step 3: Send message
            self.serial_connection.write(message.encode())
            time.sleep(0.5)
            
            # Step 4: Send CTRL+Z to submit message
            self.serial_connection.write(b'\x1A')
            time.sleep(2)  # Wait for delivery confirmation
            
            # Read response
            response = ""
            while self.serial_connection.in_waiting:
                response += self.serial_connection.read(1).decode('utf-8', errors='ignore')
            
            if "+CMGS" in response or "OK" in response:
                logger.info(f"SMS sent to {phone_number}")
                return True
            else:
                logger.error(f"SMS send failed")
                return False
                
        except Exception as e:
            logger.error(f"Exception in send_sms: {e}")
            return False
    
    
    def check_connection(self) -> bool:
        """
        Check GSM module connection status
        
        Returns:
            True if module is connected, False otherwise
        """
        if not self.serial_connection or not self.serial_connection.is_open:
            self.is_connected = False
            return False
        
        try:
            response = self.send_command("AT", wait_time=1)
            self.is_connected = "OK" in response
            return self.is_connected
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            self.is_connected = False
            return False
    
    
    def get_signal_strength(self) -> int:
        """
        Get GSM signal strength
        
        Returns:
            Signal strength (0-31) or -1 if error
        """
        if not self.is_connected:
            return -1
        
        try:
            response = self.send_command("AT+CSQ", wait_time=1)
            # Response format: +CSQ: <rssi>,<ber>
            if "+CSQ:" in response:
                parts = response.split(":")[1].split(",")[0].strip()
                return int(parts)
            return -1
        except Exception as e:
            logger.error(f"Error getting signal strength: {e}")
            return -1
    
    
    def get_battery_level(self) -> int:
        """
        Get device battery level (if supported by GSM module)
        
        Returns:
            Battery percentage (0-100) or -1 if not supported
        """
        if not self.is_connected:
            return -1
        
        try:
            response = self.send_command("AT+CBC", wait_time=1)
            # Response format: +CBC: <bcs>,<bcl>,<voltage>
            if "+CBC:" in response:
                parts = response.split(":")[1].split(",")
                return int(parts[1].strip())
            return -1
        except Exception as e:
            logger.error(f"Error getting battery level: {e}")
            return -1
    
    
    def disconnect(self):
        """Close GSM module connection"""
        try:
            if self.serial_connection and self.serial_connection.is_open:
                self.serial_connection.close()
                self.is_connected = False
                logger.info("GSM Module disconnected")
        except Exception as e:
            logger.error(f"Error during disconnect: {e}")
    
    
    def __del__(self):
        """Cleanup on object destruction"""
        self.disconnect()


# ============================================================================
# Standalone function interface (for backward compatibility)
# ============================================================================

_gsm_instance = None


def initialize_gsm(port: str = '/dev/serial0', baudrate: int = 9600) -> bool:
    """Initialize global GSM module instance"""
    global _gsm_instance
    _gsm_instance = GSMModule(port=port, baudrate=baudrate)
    return _gsm_instance.is_connected


def make_call(phone_number: str) -> bool:
    """Make a call using global GSM instance"""
    if _gsm_instance:
        return _gsm_instance.make_call(phone_number)
    return False


def hang_call() -> bool:
    """Hang up current call using global GSM instance"""
    if _gsm_instance:
        return _gsm_instance.hang_call()
    return False


def send_sms(phone_number: str, message: str) -> bool:
    """Send SMS using global GSM instance"""
    if _gsm_instance:
        return _gsm_instance.send_sms(phone_number, message)
    return False


def close_gsm():
    """Close global GSM instance"""
    global _gsm_instance
    if _gsm_instance:
        _gsm_instance.disconnect()
        _gsm_instance = None
