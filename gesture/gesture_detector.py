from __future__ import annotations

import time
from collections import deque
from time import perf_counter
from typing import Optional

from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

from config import (
    CAMERA_HEIGHT,
    CAMERA_INDEX,
    CAMERA_TARGET_FPS,
    CAMERA_WIDTH,
    FPS_SMOOTHING_WINDOW,
    MAX_NUM_HANDS,
    MEDIAPIPE_DETECTION_CONFIDENCE,
    MEDIAPIPE_TRACKING_CONFIDENCE,
)
from gesture.gesture_classifier import GestureClassifier
from gesture.gesture_history import GestureHistory


class GestureDetector(QThread):
    frame_ready = pyqtSignal(QImage, str, float, float, bool)
    gesture_detected = pyqtSignal(str, float, float)
    camera_status = pyqtSignal(bool, str)

    def __init__(self, camera_index: int = CAMERA_INDEX, parent=None) -> None:
        super().__init__(parent)
        self.camera_index = camera_index
        self._running = True
        self._fps_samples = deque(maxlen=FPS_SMOOTHING_WINDOW)

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:
        capture = None
        try:
            import cv2
            import mediapipe as mp
        except ImportError as exc:
            self.camera_status.emit(False, f"Missing dependency: {exc}")
            return

        try:
            if hasattr(cv2, "setNumThreads"):
                cv2.setNumThreads(1)
            if hasattr(cv2, "ocl"):
                cv2.ocl.setUseOpenCL(False)

            capture = self._open_camera(cv2)
            if capture is None or not capture.isOpened():
                self.camera_status.emit(False, "Unable to open the default webcam.")
                return

            classifier = GestureClassifier()
            history = GestureHistory()
            camera_ready_reported = False
            mp_hands = mp.solutions.hands
            mp_drawing = mp.solutions.drawing_utils

            with mp_hands.Hands(
                model_complexity=0,
                max_num_hands=MAX_NUM_HANDS,
                min_detection_confidence=MEDIAPIPE_DETECTION_CONFIDENCE,
                min_tracking_confidence=MEDIAPIPE_TRACKING_CONFIDENCE,
            ) as hands:
                while self._running:
                    frame_start = perf_counter()
                    ok, frame = capture.read()
                    if not ok or frame is None:
                        self.camera_status.emit(False, "Webcam frame unavailable")
                        time.sleep(0.05)
                        continue

                    label = "No hand"
                    stability = 0.0
                    hand_present = False

                    frame = cv2.flip(frame, 1)
                    frame = self._normalize_frame(cv2, frame)
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    rgb_frame.flags.writeable = False
                    results = hands.process(rgb_frame)
                    rgb_frame.flags.writeable = True

                    if not camera_ready_reported:
                        camera_ready_reported = True
                        self.camera_status.emit(True, "Webcam connected")

                    if results.multi_hand_landmarks:
                        hand_present = True
                        hand_landmarks = results.multi_hand_landmarks[0]
                        handedness: Optional[str] = None
                        if results.multi_handedness:
                            handedness = results.multi_handedness[0].classification[0].label

                        mp_drawing.draw_landmarks(
                            frame,
                            hand_landmarks,
                            mp_hands.HAND_CONNECTIONS,
                        )

                        points = [
                            (landmark.x, landmark.y, landmark.z)
                            for landmark in hand_landmarks.landmark
                        ]
                        observation = classifier.classify(points, handedness, frame_start)

                        if observation.gesture:
                            label = observation.gesture.replace("_", " ").title()
                            stability = observation.confidence
                            if observation.gesture.startswith("swipe"):
                                if history.trigger_dynamic(observation.gesture, frame_start):
                                    classifier.reset()
                                    latency_ms = (perf_counter() - frame_start) * 1000.0
                                    self.gesture_detected.emit(
                                        observation.gesture,
                                        observation.confidence,
                                        latency_ms,
                                    )
                            else:
                                triggered, smoothness = history.update_static(
                                    observation.gesture,
                                    frame_start,
                                )
                                stability = smoothness
                                if triggered:
                                    latency_ms = (perf_counter() - frame_start) * 1000.0
                                    self.gesture_detected.emit(triggered, smoothness, latency_ms)
                        else:
                            history.update_static(None, frame_start)
                            label = "Hand detected"
                    else:
                        classifier.reset()
                        history.update_static(None, frame_start)

                    fps = self._calculate_fps(frame_start)
                    self._annotate_frame(cv2, frame, label, stability, fps)
                    qimage = self._to_qimage(cv2, frame)
                    self.frame_ready.emit(qimage, label, stability, fps, hand_present)
        except Exception as exc:
            self.camera_status.emit(False, f"Camera pipeline error: {exc}")
            return
        finally:
            if capture is not None:
                capture.release()

    def _open_camera(self, cv2):
        backends = [getattr(cv2, "CAP_DSHOW", None), None]
        for backend in backends:
            capture = (
                cv2.VideoCapture(self.camera_index)
                if backend is None
                else cv2.VideoCapture(self.camera_index, backend)
            )
            if capture is not None and capture.isOpened():
                capture.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
                capture.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
                capture.set(cv2.CAP_PROP_FPS, CAMERA_TARGET_FPS)
                if hasattr(cv2, "CAP_PROP_BUFFERSIZE"):
                    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                return capture
            if capture is not None:
                capture.release()
        return None

    def _normalize_frame(self, cv2, frame):
        if len(frame.shape) == 2:
            return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        if frame.shape[2] == 4:
            return cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        return frame

    def _calculate_fps(self, frame_start: float) -> float:
        frame_time = perf_counter() - frame_start
        if frame_time > 0:
            self._fps_samples.append(1.0 / frame_time)
        if not self._fps_samples:
            return 0.0
        return sum(self._fps_samples) / len(self._fps_samples)

    def _annotate_frame(self, cv2, frame, label: str, stability: float, fps: float) -> None:
        cv2.rectangle(frame, (10, 10), (320, 110), (8, 18, 30), -1)
        cv2.putText(
            frame,
            f"Gesture: {label}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (220, 248, 255),
            2,
        )
        cv2.putText(
            frame,
            f"Stability: {stability * 100:.0f}%",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (153, 235, 255),
            2,
        )
        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (20, 98),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (153, 235, 255),
            2,
        )

    def _to_qimage(self, cv2, frame) -> QImage:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb_frame.shape
        bytes_per_line = channels * width
        return QImage(
            rgb_frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format_RGB888,
        ).copy()
