"""
lock_screen.py
A full-screen "lock" overlay for your own already-logged-in desktop
session. This is a software convenience layer, NOT a replacement for
Windows' real lock screen security - see README.md for why, and for
the security limitations of this approach.
"""

import threading
import time
import tkinter as tk
from datetime import datetime

import cv2
import keyring
from PIL import Image, ImageTk

from face_auth import FaceAuthenticator, load_config

KEYRING_SERVICE = "face-unlock-app"


class LockScreen:
    def __init__(self):
        self.cfg = load_config()
        self.unlocked = False
        self._stop_event = threading.Event()

        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#0d0d0d")
        # Disable Alt+F4 closing the window outright.
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        self._build_ui()

    def _build_ui(self):
        self.clock_label = tk.Label(
            self.root, font=("Segoe UI", 64), fg="white", bg="#0d0d0d"
        )
        self.clock_label.pack(pady=(120, 10))

        self.status_label = tk.Label(
            self.root, text="Looking for your face...",
            font=("Segoe UI", 16), fg="#9acd32", bg="#0d0d0d"
        )
        self.status_label.pack(pady=10)

        self.video_label = tk.Label(self.root, bg="#0d0d0d")
        self.video_label.pack(pady=10)

        pw_frame = tk.Frame(self.root, bg="#0d0d0d")
        pw_frame.pack(pady=30)

        tk.Label(pw_frame, text="Or enter your password:", fg="white",
                 bg="#0d0d0d", font=("Segoe UI", 11)).pack(side="left", padx=5)

        self.pw_entry = tk.Entry(pw_frame, show="*", font=("Segoe UI", 11))
        self.pw_entry.pack(side="left", padx=5)
        self.pw_entry.bind("<Return>", self._check_password)

        tk.Button(pw_frame, text="Unlock", command=self._check_password
                  ).pack(side="left", padx=5)

        self._tick_clock()

    def _tick_clock(self):
        if self.unlocked:
            return
        self.clock_label.config(text=datetime.now().strftime("%H:%M:%S"))
        self.root.after(1000, self._tick_clock)

    def _check_password(self, event=None):
        entered = self.pw_entry.get()
        username = self.cfg.get("windows_username", "")
        stored = keyring.get_password(KEYRING_SERVICE, username)

        if stored is not None and entered == stored:
            self._unlock()
        else:
            self.status_label.config(text="Wrong password.", fg="#ff5555")
            self.pw_entry.delete(0, "end")

    def _unlock(self):
        if self.unlocked:
            return
        self.unlocked = True
        self._stop_event.set()
        self.root.destroy()

    def _on_frame(self, frame, status):
        if self._stop_event.is_set():
            return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb).resize((320, 240))
        imgtk = ImageTk.PhotoImage(image=img)

        def update():
            if self.unlocked:
                return
            self.video_label.imgtk = imgtk  # keep a reference, Tkinter needs it
            self.video_label.config(image=imgtk)
            self.status_label.config(text=status, fg="#9acd32")

        self.root.after(0, update)

    def _run_face_thread(self):
        auth = FaceAuthenticator(self.cfg)

        while not self.unlocked and not self._stop_event.is_set():
            matched = auth.verify(on_frame=self._on_frame)
            if matched:
                self.root.after(0, self._unlock)
                return
            if self._stop_event.is_set():
                return

            def show_retry():
                if not self.unlocked:
                    self.status_label.config(
                        text="Not recognized - retrying. Password also works.",
                        fg="#ff9900",
                    )
            self.root.after(0, show_retry)
            time.sleep(1)

    def show(self):
        t = threading.Thread(target=self._run_face_thread, daemon=True)
        t.start()
        self.root.mainloop()
        self._stop_event.set()


def show_lock_screen():
    LockScreen().show()


if __name__ == "__main__":
    show_lock_screen()
