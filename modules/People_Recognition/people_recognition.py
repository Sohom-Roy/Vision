import os
import json
import sys
import time

# Ensure project root is on sys.path so `from utils...` works when script is run directly.
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import cv2
import numpy as np
import speech_recognition as sr
from utils.speech import speak
from utils.camera import init_camera, capture_frame, release_camera

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FACE_DATA_DIR = os.path.join(BASE_DIR, "Face_data")
MODEL_PATH = os.path.join(BASE_DIR, "trainer.yml")
NAMES_PATH = os.path.join(BASE_DIR, "names.json")
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

os.makedirs(FACE_DATA_DIR, exist_ok=True)


def _listen_for_text(prompt: str = None, timeout: int = 6, phrase_time_limit: int = 6) -> str:
    r = sr.Recognizer()
    with sr.Microphone() as source:
        if prompt:
            speak(prompt)
        r.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            return ""

    try:
        return r.recognize_google(audio).lower()
    except sr.UnknownValueError:
        return ""
    except sr.RequestError:
        speak("Speech service is unavailable. Please check your network.")
        return ""


def _load_name_map():
    if os.path.exists(NAMES_PATH):
        with open(NAMES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {int(k): v for k, v in data.items()}
    return {}


def _save_name_map(name_map):
    with open(NAMES_PATH, "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in name_map.items()}, f, indent=2)


def _build_name_map():
    existing_map = _load_name_map()
    used_names = set(existing_map.values())
    next_id = max(existing_map.keys(), default=-1) + 1

    persons = sorted(
        [d for d in os.listdir(FACE_DATA_DIR) if os.path.isdir(os.path.join(FACE_DATA_DIR, d))]
    )

    for person in persons:
        if person not in used_names:
            existing_map[next_id] = person
            next_id += 1

    _save_name_map(existing_map)
    name_to_id = {name: idx for idx, name in existing_map.items()}
    id_to_name = {idx: name for idx, name in existing_map.items()}
    return name_to_id, id_to_name


def _get_images_and_labels(name_to_id):
    face_samples = []
    ids = []

    detector = cv2.CascadeClassifier(CASCADE_PATH)

    for name, label in name_to_id.items():
        person_dir = os.path.join(FACE_DATA_DIR, name)
        if not os.path.isdir(person_dir):
            continue

        for file in sorted(os.listdir(person_dir)):
            path = os.path.join(person_dir, file)
            image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
            if image is None:
                continue

            faces = detector.detectMultiScale(
                image, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30)
            )

            if len(faces) == 0:
                # If the saved image is already cropped and cascade fails, use it directly.
                face_samples.append(image)
                ids.append(label)
                continue

            for (x, y, w, h) in faces:
                face_samples.append(image[y : y + h, x : x + w])
                ids.append(label)

    return face_samples, ids


def _get_recognizer(create_if_missing=True):
    if not hasattr(cv2, "face"):
        error_msg = (
            "opencv-contrib-python is required for face recognition (cv2.face module not found). "
            "Please install it with: pip install opencv-contrib-python"
        )
        raise RuntimeError(error_msg)

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    if os.path.exists(MODEL_PATH):
        recognizer.read(MODEL_PATH)
    elif not create_if_missing:
        return None

    return recognizer


def _do_train_model():
    ensure_data_path()
    name_to_id, id_to_name = _build_name_map()
    faces, labels = _get_images_and_labels(name_to_id)

    if not faces or not labels:
        speak("No face data found for training. Please register at least one person.")
        return

    try:
        recognizer = _get_recognizer()
    except RuntimeError as exc:
        error_message = str(exc)
        speak(error_message)
        print(error_message)
        return

    recognizer.train(faces, np.array(labels))
    recognizer.save(MODEL_PATH)

    speak("Training complete. The model is now up to date.")


def train_model():
    speak("Please tell me the name of the person to register for face data.")
    person_name = _listen_for_text(timeout=8, phrase_time_limit=6).strip()

    if not person_name:
        speak("I did not catch a name. Please try again.")
        return

    speak(f"Saving face data for {person_name}. Please look at the camera.")
    captured = capture_face_data(person_name)

    if not captured:
        speak("Could not capture face data. Training is aborted.")
        return

    _do_train_model()


def ensure_data_path():
    os.makedirs(FACE_DATA_DIR, exist_ok=True)


def _open_camera():
    init_camera(1)
    frame = capture_frame()
    if frame is not None:
        return True

    init_camera(0)
    frame = capture_frame()
    if frame is not None:
        return True

    init_camera(2)
    frame = capture_frame()
    if frame is not None:
        return True

    return False


def capture_face_data(person_name, samples=20):
    ensure_data_path()
    person_dir = os.path.join(FACE_DATA_DIR, person_name)
    os.makedirs(person_dir, exist_ok=True)

    available = _open_camera()
    if not available:
        speak("Unable to open webcam. Please connect a camera and try again.")
        return False

    speak(f"Capturing face data for {person_name}. Please look at the camera.")

    count = 0
    while count < samples:
        frame = capture_frame()
        if frame is None:
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cv2.CascadeClassifier(CASCADE_PATH).detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30)
        )

        if len(faces) == 0:
            speak("No face detected in current frame. Please look straight at the camera.")
            time.sleep(0.2)
            continue

        for (x, y, w, h) in faces:
            face_img = gray[y : y + h, x : x + w]
            file_path = os.path.join(person_dir, f"{person_name}_{int(time.time())}_{count}.jpg")
            cv2.imwrite(file_path, face_img)
            count += 1
            break

        time.sleep(0.3)

    release_camera()
    speak(f"Captured {count} images for {person_name}.")
    return True


def recognise():
    ensure_data_path()

    if not os.path.exists(MODEL_PATH):
        speak("Model not trained yet. Please create new face data first.")
        return

    name_to_id, id_to_name = _build_name_map()
    recognizer = _get_recognizer()
    face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

    available = _open_camera()
    if not available:
        speak("Unable to access camera. Please check camera connection.")
        return

    speak("Scanning the person in front of you.")
    time.sleep(1)

    frame = None
    for _ in range(10):
        frame = capture_frame()
        if frame is not None:
            break
        time.sleep(0.2)

    release_camera()
    if frame is None:
        speak("Failed to read from camera. Please ensure the camera is turned on and not in use by another program.")
        return

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))

    if len(faces) == 0:
        speak("No face detected. Please try again and look at the camera with good lighting.")
        return

    x, y, w, h = faces[0]
    face_img = gray[y : y + h, x : x + w]

    try:
        label, confidence = recognizer.predict(face_img)
    except Exception:
        speak("No trained model available. Please train the model first.")
        return

    if confidence < 70 and label in id_to_name:
        person_name = id_to_name[label]
        speak(f"{person_name} is standing in front of you.")
        return

    speak("The person standing in front of you is unknown.")
    speak("Do you want to save this person to database? Say yes or no.")

    answer = _listen_for_text(timeout=5, phrase_time_limit=4)
    if "yes" in answer:
        speak("Please tell me the name of the person.")
        name = _listen_for_text(timeout=5, phrase_time_limit=4).strip()
        if not name:
            speak("I did not get the name. Please try again next time.")
            return

        saved = capture_face_data(name)
        if saved:
            _build_name_map()
            _do_train_model()
            speak(f"{name} has been added and trained successfully.")
        else:
            speak("Could not capture face data. Please try again.")
    else:
        speak("Okay. Not saving face data. Waiting for wake word.")
