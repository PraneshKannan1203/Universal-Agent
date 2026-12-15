import math
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request


MAX_RATE_LIMIT_BUCKETS = 10000
MAX_RATE_LIMIT_WINDOW_SECONDS = 900
_rate_lock = Lock()
_rate_events: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def rate_limit_identity(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def check_rate_limit(
    identity: str,
    route: str,
    *,
    limit: int,
    window_seconds: int = 60,
) -> int | None:
    now = time.monotonic()
    bucket_key = (identity, route)
    with _rate_lock:
        for existing_key, existing_events in list(_rate_events.items()):
            while existing_events and existing_events[0] <= now - MAX_RATE_LIMIT_WINDOW_SECONDS:
                existing_events.popleft()
            if not existing_events:
                del _rate_events[existing_key]
        if bucket_key not in _rate_events and len(_rate_events) >= MAX_RATE_LIMIT_BUCKETS:
            oldest_key = min(_rate_events, key=lambda key: _rate_events[key][-1])
            del _rate_events[oldest_key]
        events = _rate_events[bucket_key]
        cutoff = now - window_seconds
        while events and events[0] <= cutoff:
            events.popleft()
        if len(events) >= limit:
            return max(1, math.ceil(window_seconds - (now - events[0])))
        events.append(now)
        return None
