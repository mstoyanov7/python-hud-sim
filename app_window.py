from __future__ import annotations

from functools import partial
from time import perf_counter

from PyQt5.QtCore import QElapsedTimer, QTimer, Qt
from PyQt5.QtGui import QKeyEvent, QPixmap
from PyQt5.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import LOG_FILE, SIMULATION_INTERVAL_MS, TOAST_DURATION_MS, WINDOW_SIZE, WINDOW_TITLE
from gesture.gesture_detector import GestureDetector
from gui.driving_scene import DrivingSceneWidget
from simulation.driving_simulation import DrivingSimulation, SimulationState
from utils.event_logger import EventLogger


class AppWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*WINDOW_SIZE)
        self.setStyleSheet(self._build_stylesheet())

        self.logger = EventLogger(LOG_FILE)
        self.app_started_at = self.logger.log_startup()
        self.simulation = DrivingSimulation()
        self.current_state = self.simulation.get_state()

        self.scene_widget = DrivingSceneWidget()
        self.scene_widget.set_state(self.current_state)

        self.debug_preview = QLabel("Waiting for webcam...")
        self.debug_preview.setAlignment(Qt.AlignCenter)
        self.debug_preview.setMinimumSize(340, 255)
        self.debug_preview.setStyleSheet(
            "background:#05131d; border:1px solid #2d5161; border-radius:12px; color:#d9fbff;"
        )

        self.status_labels = {}
        self.camera_label = QLabel("Camera: initializing")
        self.gesture_label = QLabel("Gesture: none")
        self.stability_label = QLabel("Stability: 0%")
        self.fps_label = QLabel("FPS: 0.0")
        self._last_camera_status: tuple[bool | None, str] = (None, "")

        self._build_ui()
        self._update_info_panel(self.current_state)

        self.simulation_timer = QTimer(self)
        self.simulation_timer.timeout.connect(self._on_simulation_tick)
        self.elapsed_timer = QElapsedTimer()
        self.elapsed_timer.start()
        self.last_tick_ms = self.elapsed_timer.elapsed()
        self.simulation_timer.start(SIMULATION_INTERVAL_MS)

        self.gesture_detector = GestureDetector()
        self.gesture_detector.frame_ready.connect(self._update_camera_preview)
        self.gesture_detector.gesture_detected.connect(self._handle_gesture)
        self.gesture_detector.camera_status.connect(self._update_camera_status)
        self.gesture_detector.start()

        self.logger.log_event(
            action="keyboard_shortcuts_ready",
            view_before=self.current_state.route_name,
            view_after=self.current_state.route_name,
            details="Left/Right/H/D/M keys enabled",
        )

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        layout = QHBoxLayout(root)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        layout.addWidget(self.scene_widget, stretch=4)
        layout.addWidget(self._build_side_panel(), stretch=0)

    def _build_side_panel(self) -> QWidget:
        side_panel = QFrame()
        side_panel.setObjectName("SidePanel")
        side_panel.setFixedWidth(410)
        side_layout = QVBoxLayout(side_panel)
        side_layout.setSpacing(14)

        side_layout.addWidget(self._build_status_group())
        side_layout.addWidget(self._build_controls_group())
        side_layout.addWidget(self._build_debug_group())
        side_layout.addStretch(1)
        return side_panel

    def _build_status_group(self) -> QGroupBox:
        box = QGroupBox("Simulation State")
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        fields = [
            ("route", "Current View"),
            ("maneuver", "Next Maneuver"),
            ("distance", "Distance"),
            ("speed", "Speed"),
            ("warning", "Warning"),
            ("hud", "HUD"),
            ("detail", "Detail Mode"),
            ("mute", "Mute"),
        ]
        for row, (key, label_text) in enumerate(fields):
            label = QLabel(label_text)
            value = QLabel("-")
            value.setWordWrap(True)
            grid.addWidget(label, row, 0)
            grid.addWidget(value, row, 1)
            self.status_labels[key] = value
        return box

    def _build_controls_group(self) -> QGroupBox:
        box = QGroupBox("Keyboard Fallback")
        layout = QVBoxLayout(box)
        for text, callback in [
            ("Previous View  [Left]", partial(self._execute_action, "swipe_left", "keyboard", None)),
            ("Next View  [Right]", partial(self._execute_action, "swipe_right", "keyboard", None)),
            ("Toggle HUD  [H]", partial(self._execute_action, "open_palm", "keyboard", None)),
            ("Toggle Detail  [D]", partial(self._execute_action, "two_fingers_up", "keyboard", None)),
            ("Mute / Cancel  [M]", partial(self._execute_action, "stop", "keyboard", None)),
        ]:
            button = QPushButton(text)
            button.clicked.connect(callback)
            layout.addWidget(button)
        return box

    def _build_debug_group(self) -> QGroupBox:
        box = QGroupBox("Gesture Debug")
        layout = QVBoxLayout(box)
        layout.addWidget(self.debug_preview)
        layout.addWidget(self.camera_label)
        layout.addWidget(self.gesture_label)
        layout.addWidget(self.stability_label)
        layout.addWidget(self.fps_label)
        return box

    def _on_simulation_tick(self) -> None:
        now_ms = self.elapsed_timer.elapsed()
        dt = max((now_ms - self.last_tick_ms) / 1000.0, 0.001)
        self.last_tick_ms = now_ms
        self.current_state = self.simulation.step(dt)
        self.scene_widget.set_state(self.current_state)
        self._update_info_panel(self.current_state)

    def _update_info_panel(self, state: SimulationState) -> None:
        self.status_labels["route"].setText(state.route_name)
        self.status_labels["maneuver"].setText(state.next_maneuver_label)
        self.status_labels["distance"].setText(f"{state.distance_m} m")
        self.status_labels["speed"].setText(f"{state.speed_kmh} km/h")
        self.status_labels["warning"].setText(state.warning_text)
        self.status_labels["hud"].setText("Visible" if state.hud_visible else "Hidden")
        self.status_labels["detail"].setText("Enabled" if state.detail_mode else "Disabled")
        self.status_labels["mute"].setText("Muted" if state.muted else "Live")

    def _update_camera_preview(
        self,
        image,
        label: str,
        stability: float,
        fps: float,
        hand_present: bool,
    ) -> None:
        pixmap = QPixmap.fromImage(image)
        scaled = pixmap.scaled(
            self.debug_preview.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.debug_preview.setPixmap(scaled)
        self.debug_preview.setText("")
        self.gesture_label.setText(f"Gesture: {label}")
        self.stability_label.setText(f"Stability: {stability * 100:.0f}%")
        self.fps_label.setText(f"FPS: {fps:.1f} | Hand: {'yes' if hand_present else 'no'}")

    def _update_camera_status(self, ok: bool, message: str) -> None:
        if self._last_camera_status == (ok, message):
            return
        self._last_camera_status = (ok, message)
        self.camera_label.setText(f"Camera: {message}")
        if ok:
            self.scene_widget.show_notification("Webcam ready", TOAST_DURATION_MS)
            self.logger.log_event(
                action="camera_connected",
                view_before=self.current_state.route_name,
                view_after=self.current_state.route_name,
                details=message,
            )
        else:
            self.debug_preview.clear()
            self.debug_preview.setText("Camera unavailable\nUse keyboard fallback controls.")
            self.scene_widget.show_notification("Camera unavailable. Keyboard fallback active.", 2400)
            self.logger.log_event(
                action="camera_error",
                view_before=self.current_state.route_name,
                view_after=self.current_state.route_name,
                details=message,
            )

    def _handle_gesture(self, gesture: str, stability: float, latency_ms: float) -> None:
        self._execute_action(gesture, "gesture", latency_ms, stability)

    def _execute_action(
        self,
        gesture: str,
        source: str,
        latency_ms: float | None,
        stability: float | None = None,
    ) -> None:
        before = self.simulation.current_view_name
        action_text = ""

        if gesture == "swipe_left":
            after = self.simulation.previous_route()
            action_text = "previous route"
        elif gesture == "swipe_right":
            after = self.simulation.next_route()
            action_text = "next route"
        elif gesture == "open_palm":
            visible = self.simulation.toggle_hud()
            after = self.simulation.current_view_name
            action_text = "show HUD" if visible else "hide HUD"
        elif gesture == "two_fingers_up":
            enabled = self.simulation.toggle_detail_mode()
            after = self.simulation.current_view_name
            action_text = "enable detail mode" if enabled else "disable detail mode"
        elif gesture == "stop":
            action_text = self.simulation.handle_stop_action()
            after = self.simulation.current_view_name
        else:
            after = before
            action_text = "no action"

        self.current_state = self.simulation.get_state()
        self.scene_widget.set_state(self.current_state)
        self._update_info_panel(self.current_state)

        source_label = gesture.replace("_", " ").title()
        self.scene_widget.show_notification(f"{source_label}: {action_text}", TOAST_DURATION_MS)

        details = f"source={source}"
        if stability is not None:
            details += f", stability={stability:.2f}"

        gesture_label = gesture if source == "gesture" else f"{source}:{gesture}"
        self.logger.log_gesture(
            gesture=gesture_label,
            action=action_text,
            view_before=before,
            view_after=after,
            latency_ms=latency_ms,
            details=details,
        )
        self.logger.log_event(
            action=action_text,
            view_before=before,
            view_after=after,
            details=details,
            gesture=gesture if source == "gesture" else "",
            latency_ms=latency_ms,
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Left:
            self._execute_action("swipe_left", "keyboard", None)
            return
        if event.key() == Qt.Key_Right:
            self._execute_action("swipe_right", "keyboard", None)
            return
        if event.key() == Qt.Key_H:
            self._execute_action("open_palm", "keyboard", None)
            return
        if event.key() == Qt.Key_D:
            self._execute_action("two_fingers_up", "keyboard", None)
            return
        if event.key() == Qt.Key_M:
            self._execute_action("stop", "keyboard", None)
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if hasattr(self, "gesture_detector") and self.gesture_detector.isRunning():
            self.gesture_detector.stop()
            self.gesture_detector.wait(2000)
        self.logger.log_event(
            action="application_closed",
            view_before=self.current_state.route_name,
            view_after=self.current_state.route_name,
            details=f"uptime_s={perf_counter() - self.app_started_at:.1f}",
        )
        self.logger.close()
        super().closeEvent(event)

    def _build_stylesheet(self) -> str:
        return """
        QWidget {
            background: #08131b;
            color: #e2f9ff;
            font-family: "Segoe UI";
            font-size: 13px;
        }
        QGroupBox {
            border: 1px solid #294452;
            border-radius: 14px;
            margin-top: 12px;
            padding-top: 14px;
            background: #0b1b25;
            font-weight: 700;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 14px;
            padding: 0 6px;
        }
        QLabel {
            background: transparent;
        }
        QFrame#SidePanel {
            background: #09151e;
            border: 1px solid #1f3643;
            border-radius: 18px;
        }
        QPushButton {
            background: #113042;
            border: 1px solid #3f92a5;
            border-radius: 10px;
            padding: 10px 12px;
            text-align: left;
        }
        QPushButton:hover {
            background: #164259;
        }
        """
