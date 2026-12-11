from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user


class SlidingWindowLimiter:
    """Process-local sliding-window limiter keyed by authenticated customer ID."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        now = monotonic()
        with self._lock:
            timestamps = self._requests[key]
            while timestamps and now - timestamps[0] >= self.window_seconds:
                timestamps.popleft()
            if len(timestamps) >= self.max_requests:
                return False
            timestamps.append(now)
            return True


def rate_limit(limiter: SlidingWindowLimiter):
    def check(user=Depends(get_current_user)):
        if not limiter.allow(user.id):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="AI insights limit reached. Please try again later.",
                headers={"Retry-After": str(limiter.window_seconds)},
            )
        return user

    return check
