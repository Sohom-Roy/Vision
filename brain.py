from utils.speech import speak
from modules.People_Recognition.people_recognition import recognise, train_model
from modules.Sceanic_description import describe_scene

def process_command(command):
    command = command.lower()

    if "who is" in command or "who is in front" in command or "who is in front of me" in command:
        recognise()

    elif "describe" in command or "scene" in command or "what do i see" in command or "tell me what" in command:
        describe_scene()

    elif "train" in command or "retrain" in command:
        speak("Training face recognition model now.")
        train_model()

    else:
        speak("Command not recognized. Please try again.")

    