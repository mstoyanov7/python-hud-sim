from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Optional


class EventLogger:
    def __init__(self, log_path: Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.log_path.open("a", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        if self.log_path.stat().st_size == 0:
            self._writer.writerow(
                [
                    "timestamp",
                    "event_type",
                    "gesture",
                    "action",
                    "view_before",
                    "view_after",
                    "latency_ms",
                    "details",
                ]
            )
            self._file.flush()

    def log_gesture(
        self,
        gesture: str,
        action: str,
        view_before: str,
        view_after: str,
        latency_ms: Optional[float],
        details: str = "",
    ) -> None:
        self._write_row(
            event_type="gesture",
            gesture=gesture,
            action=action,
            view_before=view_before,
            view_after=view_after,
            latency_ms=latency_ms,
            details=details,
        )

    def log_event(
        self,
        action: str,
        view_before: str,
        view_after: str,
        details: str = "",
        gesture: str = "",
        latency_ms: Optional[float] = None,
    ) -> None:
        self._write_row(
            event_type="app_event",
            gesture=gesture,
            action=action,
            view_before=view_before,
            view_after=view_after,
            latency_ms=latency_ms,
            details=details,
        )

    def log_startup(self) -> float:
        started = perf_counter()
        self.log_event(
            action="application_started",
            view_before="",
            view_after="",
            details="HUD demo launched",
        )
        return started

    def _write_row(
        self,
        event_type: str,
        gesture: str,
        action: str,
        view_before: str,
        view_after: str,
        latency_ms: Optional[float],
        details: str,
    ) -> None:
        timestamp = datetime.now().isoformat(timespec="milliseconds")
        latency_repr = "" if latency_ms is None else f"{latency_ms:.2f}"
        self._writer.writerow(
            [
                timestamp,
                event_type,
                gesture,
                action,
                view_before,
                view_after,
                latency_repr,
                details,
            ]
        )
        self._file.flush()

    def close(self) -> None:
        if not self._file.closed:
            self._file.close()
