import hashlib
import hmac
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

BCRYPT_ROUNDS = 12
PBKDF2_LEGACY_PREFIX = "pbkdf2_sha256$"
# Legacy salt retained solely for verifying pre-existing seeded accounts before immediate bcrypt rehash.
_LEGACY_MIGRATION_SALT = b"upishield_static_salt_2026"


def validate_password_strength(password: str) -> List[str]:
    """Validate password complexity and bcrypt length bounds."""
    errors: List[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if len(password.encode("utf-8")) > 72:
        errors.append("Password must not exceed 72 bytes.")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        errors.append("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        errors.append("Password must include at least one number.")
    return errors


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt with a unique random per-password salt."""
    pw_bytes = password.encode("utf-8")
    if len(pw_bytes) > 72:
        raise ValueError("Password exceeds bcrypt 72-byte limit.")
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def needs_password_rehash(hashed_password: str) -> bool:
    """Return True if stored hash uses a legacy format that should be upgraded to bcrypt."""
    return not hashed_password.startswith(("$2a$", "$2b$", "$2y$"))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against bcrypt (preferred) or legacy PBKDF2 hash for smooth DB migration."""
    if not plain_password or not hashed_password:
        return False

    pw_bytes = plain_password.encode("utf-8")
    if hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        if len(pw_bytes) > 72:
            return False
        try:
            return bcrypt.checkpw(pw_bytes, hashed_password.encode("utf-8"))
        except Exception:
            return False

    # Migration-only check for pre-existing seeded accounts (rehashed to bcrypt upon login).
    if hashed_password.startswith(PBKDF2_LEGACY_PREFIX):
        expected_key = hashlib.pbkdf2_hmac("sha256", pw_bytes, _LEGACY_MIGRATION_SALT, 100000)
        expected_hash = f"{PBKDF2_LEGACY_PREFIX}{expected_key.hex()}"
        return hmac.compare_digest(expected_hash, hashed_password)

    return False


def create_access_token(
    subject: str,
    user_id: Optional[int] = None,
    role: str = "user",
    token_version: int = 0,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed HS256 JWT access token with role, token version, and unique JTI."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "tv": int(token_version),
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": expire,
    }
    if user_id is not None:
        payload["uid"] = int(user_id)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT access token; return None if invalid or expired."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require_exp": True, "require_sub": True},
        )
        return payload
    except JWTError:
        return None


def generate_reset_token() -> str:
    """Generate a cryptographically random URL-safe password reset token."""
    return secrets.token_urlsafe(32)


def hash_reset_token(raw_token: str) -> str:
    """Hash a reset token with SHA-256 so raw tokens are never stored in the database."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def classify_risk_score(score: float) -> str:
    """
    Map a 0-100 risk score to application-defined illustrative categories:
    - 0-29:  LOW
    - 30-69: SUSPICIOUS
    - 70-100: HIGH
    """
    if score >= 70.0:
        return "HIGH"
    if score >= 30.0:
        return "SUSPICIOUS"
    return "LOW"
