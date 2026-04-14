from __future__ import annotations

from PyQt5.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen

from simulation.driving_simulation import SimulationState


class HUDRenderer:
    def draw(self, painter: QPainter, rect: QRectF, state: SimulationState) -> None:
        accent = QColor(state.accent)
        accent_soft = QColor(accent)
        accent_soft.setAlpha(95)

        self._draw_horizon_band(painter, rect, accent_soft)
        self._draw_corner_frame(painter, rect, accent)
        self._draw_status_pills(painter, rect, state, accent)

        if not state.hud_visible:
            self._draw_hidden_hint(painter, rect, accent)
            return

        self._draw_main_arrow(painter, rect, state, accent)
        self._draw_speed_panel(painter, rect, state, accent)
        self._draw_warning_banner(painter, rect, state, accent)
        self._draw_maneuver_panel(painter, rect, state, accent)
        if state.detail_mode:
            self._draw_detail_panel(painter, rect, state, accent)

    def _draw_horizon_band(self, painter: QPainter, rect: QRectF, accent: QColor) -> None:
        band_rect = QRectF(rect.left() + 70, rect.top() + 50, rect.width() - 140, 22)
        gradient = QLinearGradient(band_rect.topLeft(), band_rect.topRight())
        fade = QColor(accent)
        fade.setAlpha(0)
        gradient.setColorAt(0.0, fade)
        gradient.setColorAt(0.5, accent)
        gradient.setColorAt(1.0, fade)
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawRoundedRect(band_rect, 11, 11)

    def _draw_corner_frame(self, painter: QPainter, rect: QRectF, accent: QColor) -> None:
        pen = QPen(accent, 2)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        inset = 28
        length = 48
        corners = (
            ((rect.left() + inset, rect.top() + inset), (1, 0), (0, 1)),
            ((rect.right() - inset, rect.top() + inset), (-1, 0), (0, 1)),
            ((rect.left() + inset, rect.bottom() - inset), (1, 0), (0, -1)),
            ((rect.right() - inset, rect.bottom() - inset), (-1, 0), (0, -1)),
        )
        for origin, x_dir, y_dir in corners:
            ox, oy = origin
            painter.drawLine(QLineF(ox, oy, ox + x_dir[0] * length, oy))
            painter.drawLine(QLineF(ox, oy, ox, oy + y_dir[1] * length))

    def _draw_status_pills(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        labels = [
            f"HUD {('ON' if state.hud_visible else 'OFF')}",
            f"DETAIL {('ON' if state.detail_mode else 'OFF')}",
            f"AUDIO {('MUTED' if state.muted else 'LIVE')}",
        ]
        x = rect.left() + 42
        y = rect.top() + 92
        for label in labels:
            pill = QRectF(x, y, 134, 30)
            color = QColor(accent)
            color.setAlpha(70)
            painter.setBrush(color)
            painter.setPen(QPen(accent, 1.3))
            painter.drawRoundedRect(pill, 15, 15)
            painter.setPen(QColor("#E6FBFF"))
            painter.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
            painter.drawText(pill, Qt.AlignCenter, label)
            x += 144

    def _draw_hidden_hint(self, painter: QPainter, rect: QRectF, accent: QColor) -> None:
        panel = QRectF(rect.center().x() - 210, rect.center().y() - 28, 420, 56)
        fill = QColor("#04141F")
        fill.setAlpha(185)
        painter.setBrush(fill)
        painter.setPen(QPen(accent, 1.6))
        painter.drawRoundedRect(panel, 18, 18)
        painter.setPen(QColor("#D8FAFF"))
        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(panel, Qt.AlignCenter, "HUD hidden  |  open palm or H to restore")

    def _draw_main_arrow(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        panel = QRectF(rect.center().x() - 150, rect.top() + 112, 300, 240)
        fill = QColor("#021018")
        fill.setAlpha(170)
        painter.setBrush(fill)
        painter.setPen(QPen(accent, 2.0))
        painter.drawRoundedRect(panel, 22, 22)

        center = QPointF(panel.center().x(), panel.center().y() + 12)
        path = self._arrow_path(state.next_maneuver_code, center, 92)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(accent, 10, cap=Qt.RoundCap, join=Qt.RoundJoin))
        painter.drawPath(path)

    def _draw_speed_panel(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        left_panel = QRectF(rect.left() + 42, rect.bottom() - 210, 210, 150)
        self._draw_panel(painter, left_panel, accent)
        painter.setPen(QColor("#C9FAFF"))
        painter.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        painter.drawText(left_panel.adjusted(18, 16, -18, -90), Qt.AlignLeft, "CURRENT SPEED")
        painter.setFont(QFont("Segoe UI", 40, QFont.Bold))
        painter.drawText(left_panel.adjusted(16, 38, -16, -30), Qt.AlignLeft, f"{state.speed_kmh}")
        painter.setFont(QFont("Segoe UI", 14, QFont.Bold))
        painter.drawText(left_panel.adjusted(140, 80, -16, -20), Qt.AlignLeft, "km/h")

        limit_panel = QRectF(left_panel.right() + 20, left_panel.top(), 120, 150)
        self._draw_panel(painter, limit_panel, accent)
        painter.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        painter.drawText(limit_panel.adjusted(0, 18, 0, -100), Qt.AlignCenter, "LIMIT")
        painter.setFont(QFont("Segoe UI", 34, QFont.Bold))
        painter.drawText(limit_panel.adjusted(0, 42, 0, -20), Qt.AlignCenter, str(state.speed_limit))

    def _draw_warning_banner(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        banner = QRectF(rect.left() + 46, rect.top() + 146, 330, 70)
        fill = QColor("#2D140A" if "warning" in state.warning_text.lower() or "reduce" in state.warning_text.lower() else "#061B1C")
        fill.setAlpha(190)
        painter.setBrush(fill)
        painter.setPen(QPen(accent, 1.5))
        painter.drawRoundedRect(banner, 16, 16)
        painter.setPen(QColor("#FDF1B8" if fill.red() > 20 else "#DBFDFF"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(banner.adjusted(16, 10, -16, -36), Qt.AlignLeft, "WARNING")
        painter.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        painter.drawText(banner.adjusted(16, 28, -16, -8), Qt.AlignLeft | Qt.TextWordWrap, state.warning_text)

    def _draw_maneuver_panel(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        right_panel = QRectF(rect.right() - 318, rect.bottom() - 252, 272, 192)
        self._draw_panel(painter, right_panel, accent)
        painter.setPen(QColor("#C8FAFF"))
        painter.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        painter.drawText(right_panel.adjusted(18, 18, -18, -140), Qt.AlignLeft, "NEXT MANEUVER")
        painter.setFont(QFont("Segoe UI", 30, QFont.Bold))
        painter.drawText(
            right_panel.adjusted(18, 42, -18, -66),
            Qt.AlignLeft | Qt.TextWordWrap,
            f"{state.distance_m} m",
        )
        painter.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
        painter.drawText(
            right_panel.adjusted(18, 108, -18, -16),
            Qt.AlignLeft | Qt.TextWordWrap,
            state.next_maneuver_label,
        )

    def _draw_detail_panel(
        self,
        painter: QPainter,
        rect: QRectF,
        state: SimulationState,
        accent: QColor,
    ) -> None:
        detail_rect = QRectF(rect.center().x() - 280, rect.bottom() - 138, 560, 78)
        self._draw_panel(painter, detail_rect, accent)
        painter.setPen(QColor("#CFFBFF"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        entries = (
            ("ROUTE", state.route_name),
            ("ETA", f"{state.eta_minutes} min"),
            ("STATUS", state.hud_status),
        )
        section_width = detail_rect.width() / len(entries)
        for index, (label, value) in enumerate(entries):
            section = QRectF(
                detail_rect.left() + index * section_width,
                detail_rect.top(),
                section_width,
                detail_rect.height(),
            )
            painter.drawText(section.adjusted(18, 12, -18, -42), Qt.AlignLeft, label)
            painter.setFont(QFont("Segoe UI", 11, QFont.DemiBold))
            painter.drawText(section.adjusted(18, 34, -18, -12), Qt.AlignLeft | Qt.TextWordWrap, value)
            painter.setFont(QFont("Segoe UI", 10, QFont.Bold))

    def _draw_panel(self, painter: QPainter, rect: QRectF, accent: QColor) -> None:
        fill = QColor("#02111C")
        fill.setAlpha(185)
        painter.setBrush(fill)
        painter.setPen(QPen(accent, 1.6))
        painter.drawRoundedRect(rect, 20, 20)

    def _arrow_path(self, maneuver: str, center: QPointF, size: float) -> QPainterPath:
        path = QPainterPath()
        path.moveTo(center.x(), center.y() + size * 0.8)
        path.lineTo(center.x(), center.y() - size * 0.3)

        if maneuver == "left":
            path.lineTo(center.x() - size * 0.7, center.y() - size * 0.3)
            path.moveTo(center.x() - size * 0.7, center.y() - size * 0.3)
            path.lineTo(center.x() - size * 0.45, center.y() - size * 0.55)
            path.moveTo(center.x() - size * 0.7, center.y() - size * 0.3)
            path.lineTo(center.x() - size * 0.45, center.y() - size * 0.05)
            return path

        if maneuver == "right":
            path.lineTo(center.x() + size * 0.7, center.y() - size * 0.3)
            path.moveTo(center.x() + size * 0.7, center.y() - size * 0.3)
            path.lineTo(center.x() + size * 0.45, center.y() - size * 0.55)
            path.moveTo(center.x() + size * 0.7, center.y() - size * 0.3)
            path.lineTo(center.x() + size * 0.45, center.y() - size * 0.05)
            return path

        path.lineTo(center.x(), center.y() - size * 0.9)
        path.moveTo(center.x(), center.y() - size * 0.9)
        path.lineTo(center.x() - size * 0.22, center.y() - size * 0.66)
        path.moveTo(center.x(), center.y() - size * 0.9)
        path.lineTo(center.x() + size * 0.22, center.y() - size * 0.66)
        return path
