from __future__ import annotations

from collections import deque
from typing import Deque, Dict, Optional, Tuple

from config import GESTURE_COOLDOWN_SECONDS, STATIC_GESTURE_HISTORY, STATIC_GESTURE_STREAK


class GestureHistory:
    def __init__(
        self,
        history_size: int = STATIC_GESTURE_HISTORY,
        streak_required: int = STATIC_GESTURE_STREAK,
        cooldown_seconds: float = GESTURE_COOLDOWN_SECONDS,
    ) -> None:
        self.history_size = history_size
        self.streak_required = streak_required
        self.cooldown_seconds = cooldown_seconds
        self.static_history: Deque[Optional[str]] = deque(maxlen=history_size)
        self.last_triggered: Dict[str, float] = {}

    def update_static(self, candidate: Optional[str], timestamp: float) -> Tuple[Optional[str], float]:
        self.static_history.append(candidate)
        stability = self._stability(candidate)
        if not candidate:
            return None, 0.0
        if self._consecutive_count(candidate) >= self.streak_required and self.can_trigger(candidate, timestamp):
            self.last_triggered[candidate] = timestamp
            self.static_history.clear()
            return candidate, stability
        return None, stability

    def can_trigger(self, gesture: str, timestamp: float) -> bool:
        previous = self.last_triggered.get(gesture, -10_000.0)
        return (timestamp - previous) >= self.cooldown_seconds

    def trigger_dynamic(self, gesture: str, timestamp: float) -> bool:
        if not self.can_trigger(gesture, timestamp):
            return False
        self.last_triggered[gesture] = timestamp
        self.static_history.clear()
        return True

    def _stability(self, candidate: Optional[str]) -> float:
        if not candidate:
            return 0.0
        valid = [item for item in self.static_history if item]
        if not valid:
            return 0.0
        return valid.count(candidate) / len(valid)

    def _consecutive_count(self, candidate: str) -> int:
        count = 0
        for item in reversed(self.static_history):
            if item == candidate:
                count += 1
            else:
                break
        return count
