"""Email service: IMAP polling + SMTP sending + MIME parsing."""
from __future__ import annotations
import asyncio
import email
import email.policy
import imaplib
import os
import re
import smtplib
import sys
import tempfile
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

from . import email_store
from .email_store import EmailRecord
from .document_parser import ingest_file

# Configuration from environment
EMAIL_ADDRESS = os.environ.get("EMAIL_ADDRESS", "")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "")
IMAP_SERVER = os.environ.get("IMAP_SERVER", "imap.gmail.com")
SMTP_SERVER = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
POLL_INTERVAL = int(os.environ.get("EMAIL_POLL_INTERVAL", "15"))


def is_configured() -> bool:
    return bool(EMAIL_ADDRESS and EMAIL_PASSWORD)


# ---------------------------------------------------------------------------
# SMTP Sending
# ---------------------------------------------------------------------------

def send_email(to: str, subject: str, body: str, attachments: list[Path] | None = None) -> bool:
    """Send an email via SMTP. Returns True on success."""
    if not is_configured():
        print("[EMAIL] SMTP not configured, skipping send", file=sys.stderr)
        return False

    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        if attachments:
            for path in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(path.read_bytes())
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f"attachment; filename={path.name}")
                msg.attach(part)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)

        print(f"[EMAIL] Sent to {to}: {subject}", file=sys.stderr)
        return True

    except Exception as e:
        print(f"[EMAIL] Send failed to {to}: {e}", file=sys.stderr)
        return False


async def send_email_async(to: str, subject: str, body: str, attachments: list[Path] | None = None) -> bool:
    """Async wrapper for send_email."""
    return await asyncio.to_thread(send_email, to, subject, body, attachments)


# ---------------------------------------------------------------------------
# IMAP Polling
# ---------------------------------------------------------------------------

def fetch_new_emails() -> list[dict]:
    """Connect to IMAP, fetch UNSEEN messages, return parsed email data."""
    if not is_configured():
        return []

    results = []
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        mail.select("INBOX")

        # Only fetch UNSEEN emails from today, sent directly TO this address
        today = datetime.now().strftime("%d-%b-%Y")
        status, message_ids = mail.search(None, f'(UNSEEN SINCE {today} TO {EMAIL_ADDRESS})')
        if status != "OK" or not message_ids[0]:
            mail.logout()
            return []

        ids = message_ids[0].split()
        print(f"[EMAIL] Found {len(ids)} new email(s) from today", file=sys.stderr)

        for msg_id in ids:
            try:
                status, msg_data = mail.fetch(msg_id, "(RFC822)")
                if status != "OK":
                    continue

                raw_email = msg_data[0][1]
                parsed = email.message_from_bytes(raw_email, policy=email.policy.default)

                message_id = parsed.get("Message-ID", f"unknown-{msg_id.decode()}")
                sender = parsed.get("From", "")
                subject = parsed.get("Subject", "(nessun oggetto)")
                date_str = parsed.get("Date", "")

                # Skip if already processed
                if email_store.is_seen(message_id):
                    continue

                # Skip noreply / newsletter / automated senders
                sender_email = _extract_email_address(sender).lower()
                skip_patterns = ["noreply", "no-reply", "newsletter", "mailer-daemon", "postmaster",
                                 "posta-certificata", "legalmail", "delivery", "bounce"]
                if any(p in sender_email for p in skip_patterns):
                    print(f"[EMAIL] Skipping automated sender: {sender_email}", file=sys.stderr)
                    continue

                # Extract body
                body = _extract_body(parsed)

                # Extract attachments to temp directory
                attachment_dir = tempfile.mkdtemp(prefix="istruttoria_email_")
                attachment_paths = _extract_attachments(parsed, attachment_dir)

                results.append({
                    "message_id": message_id,
                    "sender": sender,
                    "sender_email": _extract_email_address(sender),
                    "subject": subject,
                    "date": date_str,
                    "body": body,
                    "attachment_dir": attachment_dir,
                    "attachment_paths": attachment_paths,
                    "attachment_names": [p.name for p in attachment_paths],
                })

            except Exception as e:
                print(f"[EMAIL] Error parsing message {msg_id}: {e}", file=sys.stderr)
                continue

        mail.logout()

    except Exception as e:
        print(f"[EMAIL] IMAP fetch error: {e}", file=sys.stderr)

    return results


def _extract_body(msg: email.message.Message) -> str:
    """Extract plain text body from a MIME message."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))

            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace")

            elif content_type == "text/html" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    html = payload.decode(charset, errors="replace")
                    return re.sub(r"<[^>]+>", "", html).strip()
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
            if msg.get_content_type() == "text/html":
                return re.sub(r"<[^>]+>", "", text).strip()
            return text

    return ""


def _extract_attachments(msg: email.message.Message, dest_dir: str) -> list[Path]:
    """Extract attachments from a MIME message to a directory."""
    paths = []
    for part in msg.walk():
        filename = part.get_filename()
        if filename:
            filepath = Path(dest_dir) / filename
            payload = part.get_payload(decode=True)
            if payload:
                filepath.write_bytes(payload)
                paths.append(filepath)
    return paths


def _extract_email_address(from_header: str) -> str:
    """Extract bare email address from a From header like 'Name <email@example.com>'."""
    match = re.search(r"<([^>]+)>", from_header)
    if match:
        return match.group(1)
    # Maybe it's just an email address
    match = re.search(r"[\w.+-]+@[\w.-]+", from_header)
    if match:
        return match.group(0)
    return from_header


# ---------------------------------------------------------------------------
# Background Poller
# ---------------------------------------------------------------------------

async def start_email_poller():
    """Background task: poll IMAP inbox and process new emails."""
    # Import here to avoid circular imports
    from .pipeline import process_case

    print(f"[EMAIL] Poller started. Checking {EMAIL_ADDRESS} every {POLL_INTERVAL}s", file=sys.stderr)

    while True:
        try:
            new_emails = await asyncio.to_thread(fetch_new_emails)

            for email_data in new_emails:
                mid = email_data["message_id"]
                print(f"[EMAIL] New email from {email_data['sender']}: {email_data['subject']}", file=sys.stderr)

                # Add to store
                record = EmailRecord(
                    id=mid,
                    sender=email_data["sender"],
                    subject=email_data["subject"],
                    received_at=datetime.now().isoformat(),
                    body_preview=email_data["body"][:200],
                    attachment_names=email_data["attachment_names"],
                    status="processing",
                )
                email_store.add_email(record)

                try:
                    # Ingest email body as a text file
                    ingested = []
                    body_content = (
                        f"Da: {email_data['sender']}\n"
                        f"A: {EMAIL_ADDRESS}\n"
                        f"Data: {email_data['date']}\n"
                        f"Oggetto: {email_data['subject']}\n\n"
                        f"{email_data['body']}"
                    )
                    ingested.append({
                        "filename": "email_pec.txt",
                        "type": "text",
                        "content": body_content,
                    })

                    # Ingest attachments
                    for path in email_data["attachment_paths"]:
                        ingested.append(ingest_file(path))

                    # Process through the pipeline
                    email_context = {
                        "sender": email_data["sender_email"],
                        "subject": email_data["subject"],
                        "message_id": mid,
                    }
                    result = await process_case(files=ingested, email_context=email_context)

                    # Save case and generate shareable link
                    from .case_store import save_case
                    from .pipeline import send_queued_emails
                    pratica_id = save_case(result)
                    result["pratica_id"] = pratica_id
                    result["pratica_url"] = f"/pratica/{pratica_id}"

                    # Send queued emails with pratica link — reply to the actual sender
                    await send_queued_emails(result, f"/pratica/{pratica_id}", actual_sender=email_data["sender_email"])

                    # Update store
                    email_store.update_email(mid,
                        status="completed",
                        result=result,
                        reply_sent=len(result.get("emails_sent", [])) > 0,
                        forward_sent=len(result.get("forwards_sent", [])) > 0,
                    )
                    print(f"[EMAIL] Processed: {email_data['subject']} -> /pratica/{pratica_id}", file=sys.stderr)

                except Exception as e:
                    print(f"[EMAIL] Processing error: {e}", file=sys.stderr)
                    email_store.update_email(mid, status="error", error=str(e))

        except Exception as e:
            print(f"[EMAIL] Poller error: {e}", file=sys.stderr)

        await asyncio.sleep(POLL_INTERVAL)
