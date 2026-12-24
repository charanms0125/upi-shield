import re
from typing import Optional
from urllib.parse import urlparse, urlunparse

# Redact explicit credential patterns inside previews/logs (never persist raw OTP/PIN/CVV/cards)
_OTP_PIN_PATTERN = re.compile(
    r"(?i)\b(otp|one[\s-]*time[\s-]*password|upi[\s-]*pin|pin|cvv|mpin|password|pwd|passcode)\s*(?:is|:|=|-)?\s*([A-Za-z0-9@#\$%!\*]{3,16})"
)
_CARD_PATTERN = re.compile(r"\b(?:\d[ -]?){13,19}\b")
_AADHAAR_PATTERN = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_PHONE_IN_TEXT = re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b")


def contains_sensitive_credentials(text: str) -> bool:
    """Detect if text appears to contain literal OTP, PIN, CVV, password, or card digits."""
    if not text:
        return False
    if _OTP_PIN_PATTERN.search(text):
        return True
    if _CARD_PATTERN.search(text):
        return True
    return False


def mask_sensitive_text(text: str, max_len: int = 240) -> str:
    """Mask OTP/PIN/CVV/password values, card numbers, and Aadhaar digits for safe storage/display."""
    if not text:
        return ""
    masked = _OTP_PIN_PATTERN.sub(lambda m: f"{m.group(1)}: [REDACTED]", text)
    masked = _CARD_PATTERN.sub("[CARD-REDACTED]", masked)
    masked = _AADHAAR_PATTERN.sub("[ID-REDACTED]", masked)
    masked = masked.strip()
    if len(masked) > max_len:
        return masked[:max_len] + "…"
    return masked


def mask_phone(phone: Optional[str]) -> Optional[str]:
    """Mask middle digits of a phone number while keeping last 3 digits for reference."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 6:
        return "***"
    return f"***{digits[-3:]}"


def mask_email(email: Optional[str]) -> Optional[str]:
    """Mask email local part for audit/public display."""
    if not email or "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"{local[0]}***@{domain}"
    return f"{local[0]}***{local[-1]}@{domain}"


def mask_phone_numbers_in_text(text: str) -> str:
    """Mask 10-digit Indian phone numbers in shared summaries."""
    return _PHONE_IN_TEXT.sub(lambda m: mask_phone(m.group(0)) or "***", text)


def mask_connection_url(url: Optional[str]) -> str:
    """Strip username/password credentials from database connection URIs."""
    if not url:
        return "not-configured"
    try:
        parsed = urlparse(url)
        if parsed.username or parsed.password:
            host = parsed.hostname or ""
            port = f":{parsed.port}" if parsed.port else ""
            netloc = f"***:***@{host}{port}"
            return urlunparse(parsed._replace(netloc=netloc))
        return url
    except Exception:
        return "configured (masked)"
