import speech_recognition as sr
import time
from utils.speech import speak
from utils.camera import init_camera, capture_frame, release_camera
from brain import process_command

recognizer = sr.Recognizer()

if __name__ == "__main__":
    speak(".....Vision initialising...")
    i = 1

    # Initialize and pre-warm camera to reduce delay later
    try:
        cam = init_camera(0)
        if cam is None:
            speak("Camera is not available right now. Will continue without camera, and retry when needed.")
        else:
            preview_frame = capture_frame()
            if preview_frame is None:
                speak("Camera is not available. Please connect a camera.")
    except KeyboardInterrupt:
        speak("Camera initialization was interrupted. Proceeding without camera.")
        cam = None


    while True:
        try:
            with sr.Microphone() as source:
                print("Say 'Vision' to wake me up...")
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                command = recognizer.recognize_google(audio).lower()
                print("Recognizing..." + command)

                if "vision" in command:
                    if i == 1:
                        time.sleep(1)
                        speak("Hello Sir, How can I assist you today?")
                        i += 1
                    else:
                        time.sleep(1.5)
                        speak("Yes Sir? I am listening...")

                    # Activate camera while listening for command
                    cam_frame = capture_frame()
                    if cam_frame is None:
                        speak("Camera is not available. Please check camera connection.")

                    print("Listening...")
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    command = recognizer.recognize_google(audio).lower()
                    print("Recognizing..." + command)
                    process_command(command)

                elif any(word in command for word in ["exit", "shutdown", "shut down", "quit","vision exit", "vision quit", "vision shutdown", "vision shut down"]):
                    speak("Goodbye Sir! Have a great day.")
                    break

        except sr.UnknownValueError:
            print("Could not understand audio")

        except sr.WaitTimeoutError:
            print("Listening timed out. Restarting the wake-word loop...")

        except sr.RequestError as e:
            print(f"Could not request results; {e}")

        except KeyboardInterrupt:
            print("Keyboard interrupt received. Shutting down Vision.")
            speak("Goodbye Sir! Have a great day.")
            break

        except Exception as e:
            print(f"Unexpected error: {e}")
            time.sleep(0.5)

    release_camera()

