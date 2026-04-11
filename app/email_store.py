"""In-memory store for processed email records."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
import threading


@dataclass
class EmailRecord:
    id: str
    sender: str
    subject: str
    received_at: str
    body_preview: str = ""
    attachment_names: list[str] = field(default_factory=list)
    status: str = "received"  # received | processing | completed | error
    result: dict | None = None
    reply_sent: bool = False
    forward_sent: bool = False
    error: str | None = None


_store: list[EmailRecord] = []
_lock = threading.Lock()
_seen_ids: set[str] = set()


def add_email(record: EmailRecord) -> None:
    with _lock:
        _store.append(record)
        _seen_ids.add(record.id)


def update_email(email_id: str, **fields) -> None:
    with _lock:
        for rec in _store:
            if rec.id == email_id:
                for k, v in fields.items():
                    setattr(rec, k, v)
                break


def get_all() -> list[dict]:
    with _lock:
        return [_to_dict(r) for r in reversed(_store)]


def get_by_id(email_id: str) -> dict | None:
    with _lock:
        for rec in _store:
            if rec.id == email_id:
                return _to_dict(rec)
    return None


def is_seen(email_id: str) -> bool:
    with _lock:
        return email_id in _seen_ids


def _to_dict(r: EmailRecord) -> dict:
    return {
        "id": r.id,
        "sender": r.sender,
        "subject": r.subject,
        "received_at": r.received_at,
        "body_preview": r.body_preview,
        "attachment_names": r.attachment_names,
        "status": r.status,
        "result": r.result,
        "reply_sent": r.reply_sent,
        "forward_sent": r.forward_sent,
        "error": r.error,
    }
