import re
from datetime import timezone

CLIPBOARD_EXCERPT_LIMIT = 2000
SECRET_PATTERNS = (
    re.compile(r"(?i)\b((?:authorization\s*[:=]\s*)?bearer\s+)\S+"),
    re.compile(r"(?i)\b((?:password|passwd|secret|api[_-]?key|access[_-]?token)\s*[:=]\s*)\S+"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+|AIza[A-Za-z0-9_-]{35}|sk-[A-Za-z0-9_-]{12,})\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{16,}(?:\.[A-Za-z0-9_-]+)?\b"),
    re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]+ PRIVATE KEY-----|\Z)"),
    re.compile(r"(://)[^\s/:@]+:[^\s/@]+@"),
)


def evidence_metadata(event_type: str, data: dict, *, include_clipboard_text: bool = False) -> dict:
    if event_type.startswith("CLIPBOARD_"):
        metadata = {}
        content_type = data.get("content_type")
        if content_type in ("unknown", "unicode_text", "text", "file_list", "bitmap"):
            metadata["content_type"] = content_type
        for key in ("content_length", "sequence_number", "text_length"):
            value = data.get(key)
            if type(value) is int and value >= 0:
                metadata[key] = value
        excerpt = data.get("clipboard_excerpt")
        if (include_clipboard_text and event_type == "CLIPBOARD_COPY"
                and content_type in ("unicode_text", "text") and isinstance(excerpt, str)):
            text = excerpt.replace("\x00", "")
            for pattern in SECRET_PATTERNS:
                text = pattern.sub(r"\g<1>[REDACTED_CREDENTIAL]" if pattern.groups else "[REDACTED_CREDENTIAL]", text)
            if text:
                owner = data.get("clipboard_owner")
                if isinstance(owner, str) and re.fullmatch(r"[\w .()+-]{1,90}\.exe", owner, re.I):
                    metadata["clipboard_owner"] = owner
                metadata["clipboard_excerpt"] = text[:CLIPBOARD_EXCERPT_LIMIT]
                if len(text) > CLIPBOARD_EXCERPT_LIMIT or data.get("text_truncated") is True:
                    metadata["text_truncated"] = True
        return metadata
    return {key: value for key, value in data.items()
            if key not in {"url", "text_content", "clipboard_text", "clipboard_excerpt"}}


def serialize_event(row, *, include_clipboard_text: bool = False):
    timestamp = row.timestamp
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return {
        "event_id": row.event_id, "session_id": row.exam_session_id, "student_id": row.student_id,
        "timestamp": timestamp.astimezone(timezone.utc).isoformat(),
        "event_type": row.event_type, "source": row.source,
        "data": evidence_metadata(row.event_type, row.data, include_clipboard_text=include_clipboard_text),
    }
