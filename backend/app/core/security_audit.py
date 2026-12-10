import ipaddress
import re
from pathlib import PurePosixPath
from urllib.parse import urlparse

ALLOWED_UPLOAD_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
ALLOWED_UPLOAD_MIMES = {"image/png", "image/jpeg", "image/webp", "application/pdf"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
]


def validate_upload_metadata(filename: str, mime_type: str, size_bytes: int) -> tuple[bool, str]:
    """Validate upload filename, MIME type, and size against path traversal and XSS vectors."""
    if not filename or "\x00" in filename or ".." in filename or "/" in filename or "\\" in filename:
        return False, "Invalid filename or path traversal detected"
    ext = PurePosixPath(filename.lower()).suffix
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        return False, f"File extension '{ext}' is not allowed"
    if mime_type.lower().strip() not in ALLOWED_UPLOAD_MIMES:
        return False, f"MIME type '{mime_type}' is not allowed"
    if size_bytes <= 0 or size_bytes > MAX_UPLOAD_BYTES:
        return False, f"File size must be between 1 byte and {MAX_UPLOAD_BYTES} bytes"
    return True, "ok"


def validate_safe_external_url(url: str) -> tuple[bool, str]:
    """Reject non-HTTP(S) schemes and private/loopback/metadata SSRF targets."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        return False, "Only http and https URLs are permitted"
    host = (parsed.hostname or "").lower()
    if not host or host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
        return False, "Loopback or unspecified host is not permitted"
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, "Private or link-local IP addresses are not permitted"
    except ValueError:
        pass
    return True, "ok"


def scan_text_for_secrets(text: str) -> bool:
    """Return True if text appears to contain leaked API keys or private keys."""
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)
