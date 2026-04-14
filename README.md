# Vehicle HUD Gesture Navigation Demo

Python desktop proof-of-concept for a university project on multimodal computer systems. The app simulates an automotive head-up display (HUD) over a simple driving scene and uses a laptop webcam for local hand-gesture navigation.

## Features

- Simulated vehicle HUD with turn arrow, distance, speed, warning text, route name, and maneuver text
- Three visible route views that change when swipe gestures are recognized
- Webcam gesture recognition using OpenCV and MediaPipe Hands
- Gesture debug panel with camera preview, hand landmarks, recognized gesture, stability indicator, and FPS
- CSV logging for gestures and application events
- Keyboard fallback controls for reliable classroom demos
- Fully local execution with no cloud services

## Architecture

The project is split into focused modules:

- `main.py`: application entry point and startup error handling
- `app_window.py`: main desktop window, UI layout, interaction routing, and keyboard shortcuts
- `gui/driving_scene.py`: custom painted driving scene with animated road and toast notifications
- `hud/hud_renderer.py`: HUD overlay drawing logic
- `simulation/driving_simulation.py`: fake driving state, route switching, warning cycle, and maneuver progression
- `gesture/gesture_detector.py`: webcam thread, MediaPipe processing, preview annotation, and signal emission
- `gesture/gesture_classifier.py`: static gesture heuristics and swipe motion analysis
- `gesture/gesture_history.py`: temporal smoothing, streak checks, and cooldown management
- `utils/event_logger.py`: CSV event logging
- `config.py`: shared constants, thresholds, and route definitions

## Gesture Recognition Logic

The system combines simple heuristics with temporal smoothing to keep the demo stable enough for live presentation.

This project uses the legacy MediaPipe `solutions.Hands` API because it is simpler for a defendable local prototype than the newer Tasks API, which requires separate model assets.

- `Swipe left`: wrist moves horizontally to the left across a short motion window with low vertical drift
- `Swipe right`: wrist moves horizontally to the right across a short motion window with low vertical drift
- `Open palm`: all five fingers extended; toggles HUD visibility
- `Two fingers up`: index and middle fingers extended while ring and pinky stay folded; toggles detailed HUD mode
- `Stop`: four fingers extended with the thumb folded inward; used as a practical local heuristic for stop/cancel

Stability handling:

- Static gestures must appear for several consecutive frames before they trigger
- Static gestures also require the hand to be held mostly still for a short moment
- Each gesture has a cooldown so it does not fire repeatedly every frame
- Swipe gestures require a minimum horizontal displacement and mostly monotonic movement

## Installation

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip uninstall -y opencv-python opencv-contrib-python
python -m pip install -r requirements.txt
```

## Run

```bash
python main.py
```

If the webcam cannot be opened, the app still starts and can be controlled with the keyboard fallback buttons or shortcuts.

## Gesture Mapping

| Gesture | Action |
| --- | --- |
| Swipe left | Previous route/view |
| Swipe right | Next route/view |
| Open palm | Show or hide HUD |
| Two fingers up | Toggle detailed HUD mode |
| Stop | Dismiss active warning or mute/unmute guidance |

## Keyboard Fallback

- `Left Arrow`: previous route
- `Right Arrow`: next route
- `H`: toggle HUD
- `D`: toggle detail mode
- `M`: mute/unmute guidance or cancel warning logic

## Logging

Gesture and application events are written to:

```text
logs/hud_events.csv
```

Logged fields:

- timestamp
- event type
- gesture
- action triggered
- view before change
- view after change
- latency in milliseconds
- extra details

## Troubleshooting

### Webcam does not open

- Close other apps that may be using the webcam
- Check Windows camera privacy settings
- Try unplugging and reconnecting an external webcam if used
- Use the keyboard fallback controls to continue the demo

### MediaPipe or OpenCV fails to install

- Make sure you are using Python 3.10 or 3.11
- Upgrade pip before installing dependencies
- Install inside a fresh virtual environment
- Do not keep both `opencv-python` and `opencv-contrib-python` installed together; this project should use only `opencv-contrib-python`
- If you see an error like `module 'mediapipe' has no attribute 'solutions'`, reinstall with this project's pinned MediaPipe version from `requirements.txt`

### The gestures trigger too often or not enough

- Use a well-lit room
- Keep one hand inside the camera frame
- Face the palm toward the camera for static gestures
- Hold `open palm`, `two fingers up`, and `stop` briefly in place before expecting them to trigger
- Make swipe motions horizontally and clearly across the frame with the whole hand, not just the fingers
- Adjust the thresholds in `config.py` if your webcam position differs significantly

## Limitations

- This is a prototype, not a real navigation or ADAS system
- Gesture recognition uses heuristic rules and can be sensitive to lighting, framing, and hand pose
- The stop gesture is approximated as a thumb-folded stop pose to avoid conflict with the open-palm gesture
- The driving scene is a simple animated simulation rather than a real map or 3D world
- Only one hand is tracked at a time
