# Face Unlock (Windows, Python)

A webcam face-recognition "lock screen" for your own Windows session, with
a secure password fallback. Built with OpenCV (Haar cascade detection +
LBPH recognition), Tkinter, and Windows Credential Manager.

## Read this first: what this can and can't do

Windows' real lock/login screen runs on a **secure desktop** - a separate,
isolated session that only signed Credential Providers (the mechanism
behind Windows Hello) are allowed to interact with. A normal script
running in your regular user session cannot inject input into it or
dismiss it. That's intentional: it's the same protection that stops
malware from doing exactly what we'd otherwise be trying to do here.

So this project doesn't replace Windows Hello. Instead it gives you:

- **A custom "soft lock" screen** that full-screens itself over your
  already-logged-in desktop after a short idle period, and unlocks
  itself when it recognizes your face (with a password fallback).
  This is what `lock_screen.py` does.
- **A real Windows lock** after a much longer idle period, using the
  built-in `LockWorkStation()` call - for when you actually walk away.
  Getting back in from that screen still needs your real password or
  Windows Hello, exactly as if you'd pressed Win+L yourself.

If you specifically want true OS-level face login, the supported route is
enabling **Windows Hello** in Settings (needs an IR camera on most
laptops - a few tools exist that try to trick Hello into accepting a
plain webcam, but that weakens its built-in spoofing protection, so it's
not something I'd recommend).

## Setup

```
pip install -r requirements.txt
```

If you previously installed plain `opencv-python`, remove it first so it
doesn't conflict with `opencv-contrib-python`:

```
pip uninstall opencv-python opencv-python-headless -y
```

## Usage

1. **Enroll your face** (one-time, re-run any time you want to refresh it):

   ```
   python enroll.py
   ```

   This captures ~40 webcam samples of your face, trains a local model,
   and asks for your Windows password once - which is stored in **Windows
   Credential Manager** via the `keyring` library, never in a plain file.

2. **Run the watcher**:

   ```
   python main.py
   ```

   Leave it running in a terminal. After `idle_lock_seconds` of no
   keyboard/mouse activity it shows the soft lock screen; after
   `os_lock_seconds` it locks Windows itself too.

## Configuration (`config.json`)

| Key | Meaning |
|---|---|
| `camera_index` | Which webcam to use (`0` is usually the built-in one) |
| `idle_lock_seconds` | Idle time before the soft lock screen appears |
| `os_lock_seconds` | Idle time before the *real* Windows lock triggers |
| `face_match_confidence_threshold` | Lower = stricter match (LBPH distance, not a %) |
| `consecutive_matches_required` | Good-match frames needed in a row before unlocking |
| `face_scan_timeout_seconds` | How long one webcam scan attempt runs before retrying |
| `enrollment_samples` | How many face images to capture during enrollment |

## Security notes and honest limitations

- **No liveness detection in this version.** A printed photo or a video
  of your face held up to the camera could potentially fool LBPH
  matching. This is a demo-grade biometric, not a hardened one. A solid
  next step is adding **blink detection** (eye-aspect-ratio over a few
  frames) before accepting a match - happy to add this if you want it.
- **LBPH is far less accurate than a deep embedding model.** It works
  fine for a single-user "is this roughly the enrolled face" check in
  good, consistent lighting, but it's not in the same league as
  Windows Hello's IR-based matching, or a learned embedding network.
- **The soft lock is not a true security boundary.** It's a fullscreen
  Tkinter window, not a secure desktop - someone could potentially get
  past it via Task Manager or another VT/session switch. Treat it as a
  convenience/demo layer, with the real Windows lock (`os_lock_seconds`)
  as the actual security boundary for when you're away longer.
- **Never commit `face_data/` or `models/`** to a public repo - they
  contain your actual face images and trained biometric model.
  `.gitignore` is already set up to exclude them.
- Your Windows password is stored only in Windows Credential Manager
  (`keyring`), not in `config.json` or any file on disk.

## Possible extensions

- Blink-based liveness check (landmarks via `mediapipe`, eye-aspect-ratio
  over consecutive frames) to reject still photos.
- Swap LBPH for a deep face-embedding model (`face_recognition` /
  `facenet-pytorch`) for meaningfully better accuracy - heavier install
  on Windows, but you already work with PyTorch, so this is a natural
  upgrade path.
- System tray icon (`pystray`) so it runs hidden instead of in a console
  window, plus a "Lock now" menu item.
- Auto-start at login via a shortcut in `shell:startup` or Task Scheduler.
