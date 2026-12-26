from collections import defaultdict, deque
from time import time

from fastapi import HTTPException, Request

_hits: dict[str, deque] = defaultdict(deque)


def reset() -> None:
    _hits.clear()


def limit(request: Request, key: str, max_hits: int, window_s: int = 60) -> None:
    ip = request.client.host if request.client else "unknown"
    bucket = f"{key}:{ip}"
    now = time()
    q = _hits[bucket]
    while q and now - q[0] > window_s:
        q.popleft()
    if len(q) >= max_hits:
        raise HTTPException(429, "Please wait a moment and try again")
    q.append(now)
