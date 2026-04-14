from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "hud_events.csv"


@dataclass(frozen=True)
class RouteProfile:
    name: str
    scene_style: str
    accent: str
    secondary: str
    warnings: Tuple[str, ...]
    maneuvers: Tuple[Tuple[str, str], ...]
    speed_limit: int


WINDOW_TITLE = "Vehicle HUD Gesture Navigation Demo"
WINDOW_SIZE = (1460, 880)
SIMULATION_INTERVAL_MS = 50
TOAST_DURATION_MS = 1800

CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_TARGET_FPS = 30

MEDIAPIPE_DETECTION_CONFIDENCE = 0.6
MEDIAPIPE_TRACKING_CONFIDENCE = 0.55
MAX_NUM_HANDS = 1

STATIC_GESTURE_STREAK = 7
STATIC_GESTURE_HISTORY = 8
GESTURE_COOLDOWN_SECONDS = 1.2
STATIC_STILLNESS_WINDOW_SECONDS = 0.35
STATIC_MAX_SPAN = 0.045
STATIC_MAX_PATH = 0.11
SWIPE_WINDOW_SECONDS = 0.45
SWIPE_DISTANCE_THRESHOLD = 0.22
SWIPE_VERTICAL_SLOP = 0.16
SWIPE_MONOTONIC_RATIO = 0.72
MIN_OPEN_FINGERS_FOR_SWIPE = 2
THUMB_EXTENSION_RATIO = 1.08
FINGER_OPEN_MARGIN = 0.015

FPS_SMOOTHING_WINDOW = 24

ROUTES: Tuple[RouteProfile, ...] = (
    RouteProfile(
        name="Route A - City Center",
        scene_style="city",
        accent="#58F2FF",
        secondary="#0D3B66",
        warnings=(
            "Pedestrian zone ahead",
            "Reduce speed near crossing",
            "Construction lane narrowing",
        ),
        maneuvers=(
            ("left", "Turn left onto Boulevard 6"),
            ("straight", "Continue for 400 m"),
            ("right", "Turn right toward Central Square"),
        ),
        speed_limit=50,
    ),
    RouteProfile(
        name="Route B - Ring Road",
        scene_style="ring",
        accent="#8CFF66",
        secondary="#123524",
        warnings=(
            "Fast traffic merging ahead",
            "Strong crosswind warning",
            "Speed camera in 300 m",
        ),
        maneuvers=(
            ("right", "Keep right for Ring Road exit"),
            ("straight", "Stay on the ring road"),
            ("left", "Move left after the overpass"),
        ),
        speed_limit=90,
    ),
    RouteProfile(
        name="Route C - Campus Loop",
        scene_style="campus",
        accent="#FFC857",
        secondary="#4B2E05",
        warnings=(
            "Cyclist crossing on the right",
            "School zone caution",
            "Parking barrier ahead",
        ),
        maneuvers=(
            ("straight", "Continue through the campus gate"),
            ("left", "Turn left at the library junction"),
            ("right", "Turn right toward the lab building"),
        ),
        speed_limit=35,
    ),
)
