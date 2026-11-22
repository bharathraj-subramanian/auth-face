"""
main.py
Background watcher. After a short idle period it shows the custom
face-unlock overlay (lock_screen.py). After a much longer idle period
it also locks the real Windows session via LockWorkStation() - that
one can only be undone with your real Windows password or Windows
Hello, by design (see README.md).

Run with:  python main.py
Stop with: Ctrl+C in the console.
"""

import ctypes
import json
import time
from pathlib import Path

from lock_screen import show_lock_screen

CONFIG_PATH = Path(__file__).parent / "config.json"


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_seconds():
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info))
    millis = ctypes.windll.kernel32.GetTickCount() - info.dwTime
    return millis / 1000.0


def lock_real_windows_session():
    ctypes.windll.user32.LockWorkStation()


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def main():
    cfg = load_config()
    soft_lock_after = cfg["idle_lock_seconds"]
    os_lock_after = cfg.get("os_lock_seconds")

    print(f"Watching for inactivity.")
    print(f"  - Soft (face-unlock) lock after {soft_lock_after}s idle")
    if os_lock_after:
        print(f"  - Real Windows lock after {os_lock_after}s idle")
    print("Press Ctrl+C to stop.\n")

    soft_locked = False
    os_locked_this_cycle = False

    try:
        while True:
            idle = get_idle_seconds()

            if os_lock_after and idle >= os_lock_after and not os_locked_this_cycle:
                print("Long idle reached - locking the real Windows session.")
                os_locked_this_cycle = True
                lock_real_windows_session()
                # Once Windows itself is locked, only the real password or
                # Windows Hello can get back in - this script has nothing
                # more useful to do until activity resumes after that.

            elif idle >= soft_lock_after and not soft_locked and not os_locked_this_cycle:
                soft_locked = True
                print("Idle timeout reached - showing the soft lock screen.")
                show_lock_screen()  # blocks until unlocked
                print("Unlocked. Resuming idle watch.\n")
                soft_locked = False

            if idle < soft_lock_after:
                os_locked_this_cycle = False

            time.sleep(2)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
