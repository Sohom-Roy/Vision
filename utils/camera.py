"""
Camera module for capturing frames using OpenCV (Functional Approach).
Optimized for Raspberry Pi.
"""

import cv2

# Global camera object
cap = None


def init_camera(camera_index=0):
    """Initializes the camera."""
    global cap
    try:
        # Use CAP_DSHOW on Windows to avoid Treiber hangs
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)

        if not cap.isOpened():
            # Fallback without CAP_DSHOW if unavailable
            cap.release()
            cap = cv2.VideoCapture(camera_index)

        if not cap.isOpened():
            print(f"Camera index {camera_index} is not accessible.")
            cap = None
            return None

        # Optimize for Raspberry Pi/higher speed
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        return cap

    except KeyboardInterrupt:
        print("Camera initialization interrupted by user.")
        cap = None
        return None

    except Exception as e:
        print(f"Camera initialization failed: {e}")
        cap = None
        return None


def capture_frame():
    """Captures a single frame from the camera."""
    global cap

    if cap is None or not cap.isOpened():
        init_camera()

    ret, frame = cap.read()

    if not ret:
        print("Failed to grab frame")
        return None

    return frame


def capture_image(filename="temp_image.jpg"):
    """Captures a frame and saves it to a file."""
    frame = capture_frame()

    if frame is not None:
        cv2.imwrite(filename, frame)
        return filename

    return None


def release_camera():
    """Releases the camera resource."""
    global cap

    if cap is not None and cap.isOpened():
        cap.release()
        cap = None