"""
enroll.py
Capture face samples from your webcam and train a local face-recognition
model. Run this once to set yourself up, and again any time you want to
re-enroll (new haircut, new glasses, bad lighting last time, etc).

Usage:
    python enroll.py
"""

import getpass
import json
import sys
import time
from pathlib import Path

import cv2
import keyring
import numpy as np

CONFIG_PATH = Path(__file__).parent / "config.json"
KEYRING_SERVICE = "face-unlock-app"


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)


def capture_samples(cfg):
    data_dir = Path(cfg["data_dir"]) / "user"
    data_dir.mkdir(parents=True, exist_ok=True)

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(cfg["camera_index"])
    if not cap.isOpened():
        print("Could not open the webcam. Check 'camera_index' in config.json.")
        sys.exit(1)

    print("\nLook at the camera. Slowly turn your head left/right and up/down,")
    print("and try a couple of lighting angles, while samples are captured.")
    print("Press 'q' in the camera window to stop early.\n")

    count = 0
    target = cfg["enrollment_samples"]

    while count < target:
        ok, frame = cap.read()
        if not ok:
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5, minSize=(120, 120))

        for (x, y, w, h) in faces:
            face_img = gray[y:y + h, x:x + w]
            face_img = cv2.resize(face_img, (200, 200))
            count += 1
            cv2.imwrite(str(data_dir / f"img_{count:03d}.png"), face_img)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            break  # only take the first detected face per frame

        cv2.putText(frame, f"Samples: {count}/{target}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("Enrollment - press q to stop", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        time.sleep(0.05)

    cap.release()
    cv2.destroyAllWindows()
    return count


def train_model(cfg):
    data_dir = Path(cfg["data_dir"]) / "user"
    images, labels = [], []

    for img_path in sorted(data_dir.glob("*.png")):
        img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
        if img is not None:
            images.append(img)
            labels.append(0)  # single-user model: label 0 = "you"

    if len(images) < 10:
        print("Not enough usable samples were captured.")
        print("Try again with better lighting and make sure your face is")
        print("clearly visible and well-lit during enrollment.")
        sys.exit(1)

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(images, np.array(labels))

    Path(cfg["model_path"]).parent.mkdir(parents=True, exist_ok=True)
    recognizer.save(cfg["model_path"])

    with open(cfg["labels_path"], "w") as f:
        json.dump({"0": "owner"}, f)

    print(f"\nModel trained on {len(images)} samples and saved to {cfg['model_path']}")


def store_windows_password(cfg):
    print("\nNext: your Windows password will be stored securely in Windows")
    print("Credential Manager (NOT in a plain text file). It's used only as a")
    print("manual fallback inside the lock screen if face recognition fails.\n")

    default_user = getpass.getuser()
    username = input(f"Windows username [{default_user}]: ").strip() or default_user
    password = getpass.getpass("Windows password (input hidden): ")

    keyring.set_password(KEYRING_SERVICE, username, password)
    cfg["windows_username"] = username
    save_config(cfg)
    print("Password stored securely via Windows Credential Manager.")


def main():
    cfg = load_config()
    print("=== Face Unlock Enrollment ===")
    captured = capture_samples(cfg)
    print(f"\nCaptured {captured} samples.")
    train_model(cfg)
    store_windows_password(cfg)
    print("\nEnrollment complete! You can now run: python main.py")


if __name__ == "__main__":
    main()
