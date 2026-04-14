from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import hypot
from typing import Deque, Dict, Optional, Sequence, Tuple

from config import (
    FINGER_OPEN_MARGIN,
    MIN_OPEN_FINGERS_FOR_SWIPE,
    STATIC_MAX_PATH,
    STATIC_MAX_SPAN,
    STATIC_STILLNESS_WINDOW_SECONDS,
    SWIPE_DISTANCE_THRESHOLD,
    SWIPE_MONOTONIC_RATIO,
    SWIPE_VERTICAL_SLOP,
    SWIPE_WINDOW_SECONDS,
    THUMB_EXTENSION_RATIO,
)


LandmarkPoint = Tuple[float, float, float]


@dataclass
class MotionSample:
    timestamp: float
    x: float
    y: float
    open_fingers: int


@dataclass
class GestureObservation:
    gesture: Optional[str]
    confidence: float
    finger_states: Dict[str, bool]
    swipe_dx: float = 0.0
    is_stationary: bool = False


class GestureClassifier:
    def __init__(self) -> None:
        self.motion_history: Deque[MotionSample] = deque(maxlen=24)

    def classify(
        self,
        landmarks: Sequence[LandmarkPoint],
        handedness: Optional[str],
        timestamp: float,
    ) -> GestureObservation:
        finger_states = self._finger_states(landmarks, handedness)
        open_count = sum(finger_states.values())
        self._update_motion_history(landmarks, timestamp, open_count)
        is_stationary, stillness_score = self._motion_state()

        swipe_candidate, swipe_score, swipe_dx = self._classify_swipe()
        if swipe_candidate:
            return GestureObservation(
                gesture=swipe_candidate,
                confidence=swipe_score,
                finger_states=finger_states,
                swipe_dx=swipe_dx,
                is_stationary=False,
            )

        gesture, confidence = self._classify_static(
            landmarks,
            finger_states,
            is_stationary,
            stillness_score,
        )
        return GestureObservation(
            gesture=gesture,
            confidence=confidence,
            finger_states=finger_states,
            swipe_dx=swipe_dx,
            is_stationary=is_stationary,
        )

    def reset(self) -> None:
        self.motion_history.clear()

    def _classify_static(
        self,
        landmarks: Sequence[LandmarkPoint],
        finger_states: Dict[str, bool],
        is_stationary: bool,
        stillness_score: float,
    ) -> Tuple[Optional[str], float]:
        if not is_stationary:
            return None, 0.0

        open_count = sum(finger_states.values())
        thumb_open = finger_states["thumb"]
        index_open = finger_states["index"]
        middle_open = finger_states["middle"]
        ring_open = finger_states["ring"]
        pinky_open = finger_states["pinky"]
        palm_size = self._palm_size(landmarks)

        if open_count == 5:
            spread = abs(landmarks[8][0] - landmarks[20][0]) / palm_size
            confidence = min(1.0, 0.65 + spread * 0.15 + stillness_score * 0.15)
            return "open_palm", confidence

        if index_open and middle_open and not ring_open and not pinky_open:
            fingertips_gap = abs(landmarks[8][0] - landmarks[12][0]) / palm_size
            confidence = min(1.0, 0.7 + fingertips_gap * 0.12 + stillness_score * 0.15)
            return "two_fingers_up", confidence

        if index_open and middle_open and ring_open and pinky_open and not thumb_open:
            confidence = min(1.0, 0.78 + stillness_score * 0.12)
            return "stop", confidence

        return None, 0.0

    def _classify_swipe(self) -> Tuple[Optional[str], float, float]:
        if len(self.motion_history) < 5:
            return None, 0.0, 0.0

        samples = list(self.motion_history)
        newest = samples[-1]
        oldest_index = 0
        while (
            oldest_index < len(samples) - 1
            and newest.timestamp - samples[oldest_index].timestamp > SWIPE_WINDOW_SECONDS
        ):
            oldest_index += 1
        samples = samples[oldest_index:]
        if len(samples) < 5:
            return None, 0.0, 0.0

        dx = samples[-1].x - samples[0].x
        y_values = [sample.y for sample in samples]
        dy_band = max(y_values) - min(y_values)
        average_open = sum(sample.open_fingers for sample in samples) / len(samples)
        if average_open < MIN_OPEN_FINGERS_FOR_SWIPE:
            return None, 0.0, dx
        if abs(dx) < SWIPE_DISTANCE_THRESHOLD or dy_band > SWIPE_VERTICAL_SLOP:
            return None, 0.0, dx

        direction = 1 if dx > 0 else -1
        deltas = [samples[idx + 1].x - samples[idx].x for idx in range(len(samples) - 1)]
        aligned = [delta for delta in deltas if delta * direction > 0]
        monotonic_ratio = len(aligned) / len(deltas) if deltas else 0.0
        if monotonic_ratio < SWIPE_MONOTONIC_RATIO:
            return None, 0.0, dx

        confidence = min(1.0, 0.55 + abs(dx) * 0.9 + monotonic_ratio * 0.2)
        return ("swipe_right" if dx > 0 else "swipe_left"), confidence, dx

    def _update_motion_history(
        self,
        landmarks: Sequence[LandmarkPoint],
        timestamp: float,
        open_count: int,
    ) -> None:
        wrist = landmarks[0]
        self.motion_history.append(
            MotionSample(
                timestamp=timestamp,
                x=wrist[0],
                y=wrist[1],
                open_fingers=open_count,
            )
        )

    def _motion_state(self) -> Tuple[bool, float]:
        if len(self.motion_history) < 4:
            return False, 0.0

        samples = list(self.motion_history)
        newest = samples[-1]
        oldest_index = 0
        while (
            oldest_index < len(samples) - 1
            and newest.timestamp - samples[oldest_index].timestamp > STATIC_STILLNESS_WINDOW_SECONDS
        ):
            oldest_index += 1
        samples = samples[oldest_index:]
        if len(samples) < 4:
            return False, 0.0

        x_values = [sample.x for sample in samples]
        y_values = [sample.y for sample in samples]
        span_x = max(x_values) - min(x_values)
        span_y = max(y_values) - min(y_values)

        path_distance = 0.0
        for idx in range(len(samples) - 1):
            path_distance += hypot(
                samples[idx + 1].x - samples[idx].x,
                samples[idx + 1].y - samples[idx].y,
            )

        is_stationary = (
            span_x <= STATIC_MAX_SPAN
            and span_y <= STATIC_MAX_SPAN
            and path_distance <= STATIC_MAX_PATH
        )
        if not is_stationary:
            return False, 0.0

        span_score = max(0.0, 1.0 - max(span_x, span_y) / STATIC_MAX_SPAN)
        path_score = max(0.0, 1.0 - path_distance / STATIC_MAX_PATH)
        stillness_score = (span_score + path_score) / 2.0
        return True, stillness_score

    def _finger_states(
        self,
        landmarks: Sequence[LandmarkPoint],
        handedness: Optional[str],
    ) -> Dict[str, bool]:
        palm_size = self._palm_size(landmarks)
        margin = palm_size * FINGER_OPEN_MARGIN
        return {
            "thumb": self._thumb_extended(landmarks, handedness),
            "index": landmarks[8][1] < landmarks[6][1] - margin,
            "middle": landmarks[12][1] < landmarks[10][1] - margin,
            "ring": landmarks[16][1] < landmarks[14][1] - margin,
            "pinky": landmarks[20][1] < landmarks[18][1] - margin,
        }

    def _thumb_extended(
        self,
        landmarks: Sequence[LandmarkPoint],
        handedness: Optional[str],
    ) -> bool:
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        index_mcp = landmarks[5]
        tip_distance = self._distance(thumb_tip, index_mcp)
        ip_distance = self._distance(thumb_ip, index_mcp)

        if handedness == "Left":
            horizontal_ok = thumb_tip[0] > thumb_ip[0]
        elif handedness == "Right":
            horizontal_ok = thumb_tip[0] < thumb_ip[0]
        else:
            horizontal_ok = abs(thumb_tip[0] - thumb_ip[0]) > 0.015

        return horizontal_ok and tip_distance > ip_distance * THUMB_EXTENSION_RATIO

    def _palm_size(self, landmarks: Sequence[LandmarkPoint]) -> float:
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        return max(self._distance(wrist, middle_mcp), 0.12)

    @staticmethod
    def _distance(a: LandmarkPoint, b: LandmarkPoint) -> float:
        return hypot(a[0] - b[0], a[1] - b[1])
