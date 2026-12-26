"""Small fixed-memory request budgets for the single-process local console."""

from collections import deque
from time import monotonic


class Budget:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.times: deque[float] = deque()

    def admit(self) -> bool:
        # Called synchronously on the ASGI event loop, before body parsing.
        now = monotonic()
        while self.times and self.times[0] <= now - 60:
            self.times.popleft()
        if len(self.times) >= self.capacity:
            return False
        self.times.append(now)
        return True


class Limits:
    def __init__(self):
        self.invalid = Budget(20)
        self.operator = Budget(240)
        self.expensive = Budget(30)

    def allow(self, authenticated: bool, path: str) -> bool:
        if not authenticated:
            return self.invalid.admit()
        if not self.operator.admit():
            return False
        if path.startswith("/api/lab/reports/") or path in ("/api/lab/models", "/api/lab/mcp"):
            return self.expensive.admit()
        return True
