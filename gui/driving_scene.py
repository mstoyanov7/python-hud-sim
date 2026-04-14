from __future__ import annotations

from PyQt5.QtCore import QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QWidget

from hud.hud_renderer import HUDRenderer
from simulation.driving_simulation import SimulationState


class DrivingSceneWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(900, 620)
        self._state: SimulationState | None = None
        self._hud_renderer = HUDRenderer()
        self._notification_text = ""
        self._notification_visible = False
        self._notification_timer = QTimer(self)
        self._notification_timer.setSingleShot(True)
        self._notification_timer.timeout.connect(self._clear_notification)

    def set_state(self, state: SimulationState) -> None:
        self._state = state
        self.update()

    def show_notification(self, message: str, duration_ms: int) -> None:
        self._notification_text = message
        self._notification_visible = True
        self._notification_timer.start(duration_ms)
        self.update()

    def _clear_notification(self) -> None:
        self._notification_visible = False
        self.update()

    def paintEvent(self, event) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        painter.fillRect(rect, QColor("#04080D"))
        if not self._state:
            painter.setPen(QColor("#C8FAFF"))
            painter.setFont(QFont("Segoe UI", 20, QFont.Bold))
            painter.drawText(rect, Qt.AlignCenter, "Initializing driving simulation...")
            return

        self._draw_background(painter, rect, self._state)
        self._draw_scene_decoration(painter, rect, self._state)
        self._hud_renderer.draw(painter, rect, self._state)
        if self._notification_visible and self._notification_text:
            self._draw_notification(painter, rect)

    def _draw_background(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        if state.scene_style == "city":
            gradient.setColorAt(0.0, QColor("#19344F"))
            gradient.setColorAt(0.5, QColor("#2E5A73"))
            gradient.setColorAt(1.0, QColor("#111720"))
        elif state.scene_style == "ring":
            gradient.setColorAt(0.0, QColor("#16311A"))
            gradient.setColorAt(0.5, QColor("#244A30"))
            gradient.setColorAt(1.0, QColor("#0D1317"))
        else:
            gradient.setColorAt(0.0, QColor("#4D3828"))
            gradient.setColorAt(0.5, QColor("#665036"))
            gradient.setColorAt(1.0, QColor("#16120F"))
        painter.fillRect(rect, gradient)

        horizon_rect = QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.52)
        haze = QColor(state.accent)
        haze.setAlpha(28)
        painter.fillRect(horizon_rect, haze)

    def _draw_scene_decoration(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        self._draw_horizon_glow(painter, rect, state)
        self._draw_road(painter, rect, state)
        if state.scene_style == "city":
            self._draw_city_silhouette(painter, rect, state)
        elif state.scene_style == "ring":
            self._draw_ring_landscape(painter, rect, state)
        else:
            self._draw_campus_landscape(painter, rect, state)

    def _draw_horizon_glow(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        band = QRectF(rect.left(), rect.height() * 0.36, rect.width(), 90)
        gradient = QLinearGradient(band.topLeft(), band.bottomLeft())
        top = QColor(state.accent)
        top.setAlpha(95)
        bottom = QColor(state.accent)
        bottom.setAlpha(0)
        gradient.setColorAt(0.0, top)
        gradient.setColorAt(1.0, bottom)
        painter.fillRect(band, gradient)

    def _draw_road(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        road_top = rect.height() * 0.46
        road_path = QPainterPath()
        road_path.moveTo(rect.width() * 0.34, road_top)
        road_path.lineTo(rect.width() * 0.66, road_top)
        road_path.lineTo(rect.width() * 0.88, rect.height())
        road_path.lineTo(rect.width() * 0.12, rect.height())
        road_path.closeSubpath()

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#1A1D21"))
        painter.drawPath(road_path)

        edge_pen = QPen(QColor("#E8F4FF"), 4)
        painter.setPen(edge_pen)
        painter.drawLine(int(rect.width() * 0.34), int(road_top), int(rect.width() * 0.12), int(rect.height()))
        painter.drawLine(int(rect.width() * 0.66), int(road_top), int(rect.width() * 0.88), int(rect.height()))

        painter.setPen(QPen(QColor("#F3F3F3"), 4, Qt.SolidLine, Qt.RoundCap))
        for segment in range(7):
            progress = (segment / 7 + state.lane_phase) % 1.0
            y0 = road_top + (rect.height() - road_top) * progress
            y1 = road_top + (rect.height() - road_top) * min(progress + 0.07, 1.0)
            width_scale = progress
            x_center = rect.width() / 2
            offset = 7 + width_scale * 18
            painter.drawLine(int(x_center - offset), int(y0), int(x_center - offset * 1.7), int(y1))
            painter.drawLine(int(x_center + offset), int(y0), int(x_center + offset * 1.7), int(y1))

        accent_pen = QPen(QColor(state.accent), 2)
        accent_pen.setDashPattern([8, 6])
        painter.setPen(accent_pen)
        painter.drawLine(int(rect.width() * 0.28), int(road_top + 8), int(rect.width() * 0.07), int(rect.height()))
        painter.drawLine(int(rect.width() * 0.72), int(road_top + 8), int(rect.width() * 0.93), int(rect.height()))

    def _draw_city_silhouette(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        painter.setPen(Qt.NoPen)
        building_color = QColor("#0B1826")
        painter.setBrush(building_color)
        base_y = rect.height() * 0.46
        widths = [48, 86, 60, 110, 72, 64, 92]
        heights = [110, 180, 145, 220, 130, 165, 195]
        x = 32
        for width, height in zip(widths, heights):
            painter.drawRect(QRectF(x, base_y - height, width, height))
            x += width + 18
        x = rect.width() - 48
        for width, height in zip(widths, heights):
            painter.drawRect(QRectF(x - width, base_y - height, width, height))
            x -= width + 18

        painter.setPen(QPen(QColor(state.accent), 1))
        for offset in range(12):
            y = base_y - 10 - offset * 18
            painter.drawLine(24, int(y), int(rect.width() - 24), int(y))

    def _draw_ring_landscape(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        painter.setPen(QPen(QColor("#B7FFC9"), 3))
        base_y = rect.height() * 0.44
        painter.drawArc(int(rect.width() * 0.05), int(base_y - 120), int(rect.width() * 0.35), 210, 0, 180 * 16)
        painter.drawArc(int(rect.width() * 0.60), int(base_y - 90), int(rect.width() * 0.30), 170, 0, 180 * 16)
        painter.setPen(QPen(QColor(state.accent), 2, Qt.DashLine))
        painter.drawLine(48, int(base_y + 12), int(rect.width() - 48), int(base_y + 12))

        sign_rect = QRectF(rect.width() * 0.70, base_y - 78, 160, 56)
        painter.setBrush(QColor("#0C2015"))
        painter.setPen(QPen(QColor(state.accent), 2))
        painter.drawRoundedRect(sign_rect, 10, 10)
        painter.setPen(QColor("#E4FFE9"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.drawText(sign_rect, Qt.AlignCenter, "RING ROAD")

    def _draw_campus_landscape(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        painter.setPen(QPen(QColor("#A6E0B5"), 2))
        base_y = rect.height() * 0.45
        for x in range(30, int(rect.width() - 30), 96):
            painter.drawLine(x, int(base_y - 20), x + 18, int(base_y - 74))
            painter.drawEllipse(x - 18, int(base_y - 96), 48, 36)

        painter.setPen(QPen(QColor(state.accent), 1.5, Qt.DotLine))
        for y in range(int(base_y - 120), int(base_y + 10), 30):
            painter.drawLine(24, y, int(rect.width() - 24), y)

    def _draw_notification(self, painter: QPainter, rect: QRectF) -> None:
        bubble = QRectF(rect.center().x() - 210, rect.top() + 22, 420, 54)
        painter.setBrush(QColor(4, 20, 30, 220))
        painter.setPen(QPen(QColor("#DAFBFF"), 1.4))
        painter.drawRoundedRect(bubble, 20, 20)
        painter.setPen(QColor("#F1FEFF"))
        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        painter.drawText(bubble, Qt.AlignCenter, self._notification_text)
