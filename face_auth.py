"""
face_auth.py
Loads the trained model and checks a live webcam feed against it.
"""

import json
import time
from pathlib import Path

import cv2

CONFIG_PATH = Path(__file__).parent / "config.json"


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


class FaceAuthenticator:
    def __init__(self, cfg=None):
        self.cfg = cfg or load_config()
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.recognizer.read(self.cfg["model_path"])
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

    def verify(self, on_frame=None, timeout_seconds=None):
        """
        Opens the webcam and looks for a face matching the enrolled model.
        Returns True as soon as a confident match is found, False on timeout.

        on_frame: optional callback(frame_bgr, status_text) called for every
                  processed frame - useful for showing a live preview in a GUI.
        """
        cap = cv2.VideoCapture(self.cfg["camera_index"])
        if not cap.isOpened():
            return False

        consecutive = 0
        needed = self.cfg["consecutive_matches_required"]
        threshold = self.cfg["face_match_confidence_threshold"]
        timeout = timeout_seconds or self.cfg["face_scan_timeout_seconds"]
        deadline = time.time() + timeout

        matched = False
        try:
            while time.time() < deadline:
                ok, frame = cap.read()
                if not ok:
                    continue

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(
                    gray, 1.3, 5, minSize=(120, 120)
                )

                status = "Looking for your face..."
                if len(faces) > 0:
                    x, y, w, h = faces[0]
                    face_img = cv2.resize(gray[y:y + h, x:x + w], (200, 200))
                    label, confidence = self.recognizer.predict(face_img)
                    # Lower confidence == better match for LBPH (it's a distance).
                    if confidence < threshold:
                        consecutive += 1
                        status = f"Match {consecutive}/{needed} (confidence {confidence:.0f})"
                    else:
                        consecutive = 0
                        status = f"Face not recognized (confidence {confidence:.0f})"
                else:
                    consecutive = 0

                if on_frame:
                    on_frame(frame, status)

                if consecutive >= needed:
                    matched = True
                    break
        finally:
            cap.release()

        return matched
