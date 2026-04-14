from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Tuple

from config import ROUTES, RouteProfile


@dataclass
class SimulationState:
    route_name: str
    scene_style: str
    accent: str
    secondary: str
    next_maneuver_code: str
    next_maneuver_label: str
    distance_m: int
    speed_kmh: int
    speed_limit: int
    warning_text: str
    hud_visible: bool
    detail_mode: bool
    muted: bool
    lane_phase: float
    eta_minutes: int
    hud_status: str


class DrivingSimulation:
    def __init__(self, routes: Tuple[RouteProfile, ...] = ROUTES) -> None:
        self.routes = routes
        self.route_index = 0
        self.maneuver_index = 0
        self.hud_visible = True
        self.detail_mode = False
        self.muted = False
        self.warning_text = "Guidance ready"
        self.warning_active = False
        self.time_s = 0.0
        self.distance_to_maneuver = 520.0
        self.speed_kmh = 42.0
        self.lane_phase = 0.0
        self.warning_timer = 0.0
        self.warning_hold = 0.0
        self.notice_text = ""
        self.notice_hold = 0.0

    @property
    def current_route(self) -> RouteProfile:
        return self.routes[self.route_index]

    @property
    def current_view_name(self) -> str:
        return self.current_route.name

    def step(self, dt: float) -> SimulationState:
        self.time_s += dt
        route = self.current_route
        speed_base = {
            "city": 42.0,
            "ring": 78.0,
            "campus": 28.0,
        }[route.scene_style]
        speed_swing = {
            "city": 10.0,
            "ring": 14.0,
            "campus": 8.0,
        }[route.scene_style]
        self.speed_kmh = max(
            18.0,
            speed_base
            + speed_swing * math.sin(self.time_s * 0.75 + self.route_index)
            + 4.0 * math.cos(self.time_s * 0.33),
        )

        distance_delta = (self.speed_kmh / 3.6) * dt * 0.8
        self.distance_to_maneuver -= distance_delta
        if self.distance_to_maneuver <= 25:
            self.maneuver_index = (self.maneuver_index + 1) % len(route.maneuvers)
            self.distance_to_maneuver = 430 + 130 * (1 + math.sin(self.time_s * 0.4))
            self.notice_text = "Next maneuver updated"
            self.notice_hold = 1.7

        self.lane_phase = (self.lane_phase + dt * (self.speed_kmh / 55.0)) % 1.0
        self._update_warnings(dt)

        if self.notice_hold > 0:
            self.notice_hold = max(0.0, self.notice_hold - dt)

        return self.get_state()

    def get_state(self) -> SimulationState:
        route = self.current_route
        maneuver_code, maneuver_label = route.maneuvers[self.maneuver_index]
        warning_text = self.notice_text if self.notice_hold > 0 else self.warning_text
        hud_status = "VISIBLE" if self.hud_visible else "HIDDEN"
        if self.muted:
            hud_status += " | MUTED"
        if self.detail_mode:
            hud_status += " | DETAIL"
        eta_minutes = max(2, 12 - self.route_index * 2 + self.maneuver_index)
        return SimulationState(
            route_name=route.name,
            scene_style=route.scene_style,
            accent=route.accent,
            secondary=route.secondary,
            next_maneuver_code=maneuver_code,
            next_maneuver_label=maneuver_label,
            distance_m=max(20, int(self.distance_to_maneuver)),
            speed_kmh=int(round(self.speed_kmh)),
            speed_limit=route.speed_limit,
            warning_text=warning_text,
            hud_visible=self.hud_visible,
            detail_mode=self.detail_mode,
            muted=self.muted,
            lane_phase=self.lane_phase,
            eta_minutes=eta_minutes,
            hud_status=hud_status,
        )

    def next_route(self) -> str:
        self.route_index = (self.route_index + 1) % len(self.routes)
        self._reset_route_progress("Switched to next route")
        return self.current_view_name

    def previous_route(self) -> str:
        self.route_index = (self.route_index - 1) % len(self.routes)
        self._reset_route_progress("Switched to previous route")
        return self.current_view_name

    def toggle_hud(self) -> bool:
        self.hud_visible = not self.hud_visible
        self.notice_text = "HUD shown" if self.hud_visible else "HUD hidden"
        self.notice_hold = 1.5
        return self.hud_visible

    def toggle_detail_mode(self) -> bool:
        self.detail_mode = not self.detail_mode
        self.notice_text = "Detail mode enabled" if self.detail_mode else "Detail mode disabled"
        self.notice_hold = 1.6
        return self.detail_mode

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.muted:
            self.warning_text = "Navigation guidance muted"
            self.warning_active = False
        else:
            self.warning_text = "Voice guidance restored"
        self.notice_hold = 0.0
        return self.muted

    def handle_stop_action(self) -> str:
        if self.warning_active:
            self.warning_text = "Warning cleared"
            self.warning_active = False
            self.notice_text = "Warning dismissed"
            self.notice_hold = 1.6
            return "warning dismissed"
        muted = self.toggle_mute()
        return "muted guidance" if muted else "unmuted guidance"

    def _reset_route_progress(self, notice: str) -> None:
        self.maneuver_index = 0
        self.distance_to_maneuver = 520.0
        self.warning_text = notice
        self.warning_active = False
        self.notice_text = notice
        self.notice_hold = 1.8

    def _update_warnings(self, dt: float) -> None:
        if self.muted:
            self.warning_active = False
            return

        self.warning_timer += dt
        if self.warning_active:
            self.warning_hold = max(0.0, self.warning_hold - dt)
            if self.warning_hold == 0:
                self.warning_text = "Lane guidance active"
                self.warning_active = False
            return

        if self.warning_timer >= 7.0:
            route = self.current_route
            warning_index = int(self.time_s // 7) % len(route.warnings)
            self.warning_text = route.warnings[warning_index]
            self.warning_active = True
            self.warning_hold = 3.2
            self.warning_timer = 0.0
