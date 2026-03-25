import os
import sys

# Ensure project root is on path when running this module directly.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from modules.People_Recognition.people_recognition import train_model


if __name__ == "__main__":
    train_model()
