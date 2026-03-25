import os
import cv2
from utils.speech import speak
from utils.camera import capture_frame, release_camera

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VISIONASSIST_MODELS_DIR = os.path.join(BASE_DIR, "visionassist", "models")
MODEL_FILE = os.path.join(VISIONASSIST_MODELS_DIR, "MobileNetSSD_deploy.caffemodel")
CONFIG_FILE = os.path.join(VISIONASSIST_MODELS_DIR, "MobileNetSSD_deploy.prototxt")

CLASS_NAMES = [
    "background", "aeroplane", "bicycle", "bird", "boat", "bottle", "bus", "car", "cat", "chair",
    "cow", "diningtable", "dog", "horse", "motorbike", "person", "pottedplant", "sheep", "sofa", "train", "tvmonitor"
]

# Mapping to friendly category words.
OBJECT_LABELS = {
    "person": "a person",
    "car": "a car",
    "bus": "a bus",
    "motorbike": "a motorbike",
    "train": "a train",
    "bicycle": "a bicycle",
    "truck": "a vehicle",
    "chair": "a chair",
    "sofa": "a sofa",
    "diningtable": "a table",
    "pottedplant": "a plant",
    "tree": "a tree",
    "dog": "a dog",
    "cat": "a cat",
}

ROAD_OBJECTS = {"car", "bus", "motorbike", "train", "bicycle"}
INDOOR_FURNITURE = {"chair", "sofa", "diningtable"}
NATURE_OBJECTS = {"pottedplant", "tree", "bird"}


def _load_net():
    if not os.path.exists(MODEL_FILE) or not os.path.exists(CONFIG_FILE):
        speak("Scene module models are missing. Please place MobileNetSSD_deploy.caffemodel and MobileNetSSD_deploy.prototxt in visionassist/models.")
        return None

    net = cv2.dnn.readNetFromCaffe(CONFIG_FILE, MODEL_FILE)
    return net


def _format_poetic_scene(detected):
    phrases = []

    if "person" in detected:
        phrases.append("a gentle figure standing close to you")
    if detected.intersection(ROAD_OBJECTS):
        phrases.append("vehicles humming along an unseen road")
    if detected.intersection(INDOOR_FURNITURE):
        furniture = sorted(detected.intersection(INDOOR_FURNITURE))
        phrases.append("a quiet corner with " + ", ".join(furniture))
    if detected.intersection(NATURE_OBJECTS):
        phrases.append("green life touching the edges of your vision")

    # Add explicit object listing if nothing else
    if not phrases:
        if detected:
            nouns = ", ".join(sorted(detected))
            phrases.append(f"shapes of {nouns} drifting in this frame")

    if not phrases:
        return "The scene is hazy; I cannot spot any familiar object clearly."

    sentence = "In this moment, I perceive " + ", and ".join(phrases) + "."
    return sentence


def describe_scene(confidence_threshold: float = 0.4):
    speak("Capturing the scene. Please hold still for a second.")

    net = _load_net()
    if net is None:
        return

    frame = capture_frame()
    if frame is None:
        speak("Camera frame not available right now. Please check the camera.")
        return

    (h, w) = frame.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 0.007843, (300, 300), 127.5)
    net.setInput(blob)
    detections = net.forward()

    detected_objects = set()

    for i in range(detections.shape[2]):
        confidence = detections[0, 0, i, 2]
        if confidence < confidence_threshold:
            continue

        class_id = int(detections[0, 0, i, 1])
        if class_id < 0 or class_id >= len(CLASS_NAMES):
            continue

        label = CLASS_NAMES[class_id]
        if label == "background":
            continue

        detected_objects.add(label)

    release_camera()

    if not detected_objects:
        speak("I do not see any known objects clearly. Please try again with better lighting and distance.")
        return

    poetic = _format_poetic_scene(detected_objects)
    speak(poetic)

    # Optional extra fiery phrase for edge details
    detail_phrases = []
    if "person" in detected_objects and detected_objects.intersection(ROAD_OBJECTS):
        detail_phrases.append("The world feels alive: human and motion sharing the same space.")
    if detected_objects.intersection(NATURE_OBJECTS) and detected_objects.intersection(ROAD_OBJECTS):
        detail_phrases.append("Nature and city are woven together in this instant.")

    if detail_phrases:
        speak(" ".join(detail_phrases))
