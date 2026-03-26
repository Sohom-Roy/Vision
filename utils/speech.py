"""
Speech Module for VisionAssist
Handles voice input recognition and text-to-speech output
Designed for offline operation on Raspberry Pi
"""

import pyttsx3
import speech_recognition as sr
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def speak(text: str, rate: int = 150, volume: float = 0.9) -> bool:
    """
    Convert text to speech using pyttsx3 (offline)
    
    Args:
        text: String to speak
        rate: Speech rate (words per minute)
        volume: Volume level (0.0 to 1.0)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', rate)
        engine.setProperty('volume', volume)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        logger.info(f"Spoke: {text}")
        return True
    except Exception as e:
        logger.error(f"Speech error: {e}")
        return False


def listen_command(timeout: int = 10, language: str = 'en-in') -> str:
    """
    Capture voice input from microphone and convert to text
    
    Args:
        timeout: Maximum time to listen (in seconds)
        language: Language code (default: Indian English)
    
    Returns:
        Recognized text or empty string if failed
    """
    recognizer = sr.Recognizer()
    
    try:
        # Adjust for ambient noise
        with sr.Microphone() as source:
            logger.info("Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
            # Listen for audio
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=10)
        
        # Recognize speech using Google Speech Recognition (requires internet)
        # For offline, consider using PocketSphinx
        try:
            text = recognizer.recognize_google(audio, language=language)
            logger.info(f"Recognized: {text}")
            return text.lower()
        except sr.UnknownValueError:
            logger.warning("Could not understand audio")
            speak("Sorry, I did not understand")
            return ""
        except sr.RequestError as e:
            logger.error(f"Speech recognition service error: {e}")
            speak("Speech recognition service is unavailable")
            return ""
            
    except sr.UnknownValueError:
        logger.warning("Speech not recognized")
        speak("Sorry, I did not understand")
        return ""
    except sr.RequestError as e:
        logger.error(f"Microphone error: {e}")
        speak("Microphone error")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error in listen_command: {e}")
        speak("An error occurred")
        return ""


def ask_user(question: str, timeout: int = 10) -> str:
    """
    Ask user a question and get voice response
    
    Args:
        question: Question to ask
        timeout: Maximum listening time
    
    Returns:
        User's spoken response
    """
    speak(question)
    response = listen_command(timeout=timeout)
    return response