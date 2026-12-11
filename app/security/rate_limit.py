"""Limitador de solicitudes en memoria para el formulario de contacto."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque


class RateLimiter:
    """Ventana deslizante por clave (por ejemplo, IP del visitante).

    Es suficiente para una tienda de un solo proceso. Si en el futuro se
    despliega con varios procesos o servidores, deberá reemplazarse por un
    almacenamiento compartido.
    """

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = max(1, limit)
        self.window_seconds = max(1, window_seconds)
        self._events: dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] < cutoff:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(now)
            return True

    def retry_after(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            events = self._events.get(key)
            if not events:
                return 0
            oldest = events[0]
        return max(1, int(self.window_seconds - (now - oldest)) + 1)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()
