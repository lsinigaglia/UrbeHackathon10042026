"""In-memory store for processed cases. Each case gets a short shareable ID."""
from __future__ import annotations
import hashlib
import threading
import time


_cases: dict[str, dict] = {}
_lock = threading.Lock()


def generate_id() -> str:
    """Generate a short unique case ID."""
    raw = f"{time.time()}-{len(_cases)}".encode()
    return hashlib.sha256(raw).hexdigest()[:8]


def save_case(result: dict, case_id: str | None = None) -> str:
    """Save a case result and return its ID."""
    if not case_id:
        case_id = generate_id()
    with _lock:
        _cases[case_id] = result
    return case_id


def get_case(case_id: str) -> dict | None:
    with _lock:
        return _cases.get(case_id)
