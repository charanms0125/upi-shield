import os
import secrets
from typing import List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "UPI SHIELD"
    PROJECT_VERSION: str = "2.0.0"
    API_V1_STR: str = "/api"
    APP_ENV: str = os.getenv("APP_ENV", "development").lower()

    # Security — never ship a hardcoded production secret
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    RESET_TOKEN_EXPIRE_MINUTES: int = 30
    AUTH_COOKIE_NAME: str = "upishield_access_token"
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() in ("true", "1", "yes")
    EXPOSE_DEV_RESET_TOKEN: bool = os.getenv("EXPOSE_DEV_RESET_TOKEN", "true").lower() in ("true", "1", "yes")
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() in ("true", "1", "yes")

    # Deployment detection
    IS_VERCEL: bool = os.getenv("VERCEL", "").lower() in ("1", "true", "yes")

    # Database (SQLite local default, PostgreSQL production supported)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./upi_shield.db")

    # Optional MongoDB Mirror
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://127.0.0.1:27017")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "upi_shield")
    MONGODB_ENABLED: bool = os.getenv("MONGODB_ENABLED", "false").lower() in ("true", "1", "yes")

    # CORS — explicit origins only (never "*" with credentials)
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # File uploads (stored outside static web root)
    UPLOAD_DIR: str = os.getenv(
        "UPLOAD_DIR",
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads"),
    )
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB

    # Backend-only AI Assistant LLM configuration (NEVER exposed to frontend)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "auto").lower()  # auto, gemini, openai, none
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY") or None
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY") or None
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Optional Threat Intelligence API key (static-first; no SSRF/redirect fetching)
    GOOGLE_SAFE_BROWSING_API_KEY: Optional[str] = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY") or None

    # Risk Engine Weights
    WEIGHT_MESSAGE: float = 0.20
    WEIGHT_URL: float = 0.15
    WEIGHT_UPI: float = 0.15
    WEIGHT_TRANSACTION_ANOMALY: float = 0.20
    WEIGHT_BEHAVIOUR: float = 0.15
    WEIGHT_GRAPH: float = 0.15

    # Application-defined illustrative risk thresholds (calibrated on evaluation data)
    RISK_LOW_MAX: float = 29.0
    RISK_SUSPICIOUS_MAX: float = 69.0

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES", mode="before")
    @classmethod
    def parse_access_token_minutes(cls, value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return 60 * 24
        return value

    @field_validator("RESET_TOKEN_EXPIRE_MINUTES", mode="before")
    @classmethod
    def parse_reset_token_minutes(cls, value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return 30
        return value

    @field_validator("MAX_UPLOAD_BYTES", mode="before")
    @classmethod
    def parse_max_upload_bytes(cls, value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return 5 * 1024 * 1024
        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip() and item.strip() != "*"]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip() and str(item).strip() != "*"]
        return value

    def resolve_secret_key(self) -> str:
        """Return configured SECRET_KEY, or fail in production / generate ephemeral key in dev."""
        if self.SECRET_KEY and len(self.SECRET_KEY) >= 32:
            return self.SECRET_KEY
        if self.APP_ENV == "production":
            raise RuntimeError(
                "SECRET_KEY environment variable must be set to at least 32 characters in production."
            )
        if not self.SECRET_KEY:
            generated = secrets.token_urlsafe(48)
            object.__setattr__(self, "SECRET_KEY", generated)
            print(
                "[SECURITY] SECRET_KEY not set — generated ephemeral development key for this process. "
                "Set SECRET_KEY in .env for persistent sessions."
            )
        return self.SECRET_KEY

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_vercel(self) -> bool:
        return self.IS_VERCEL

    def apply_runtime_defaults(self) -> None:
        """Apply safe runtime adjustments for managed Postgres and serverless (Vercel) environments."""
        db_url = (self.DATABASE_URL or "").strip()
        # Normalize legacy postgres:// scheme for SQLAlchemy 2.x
        if db_url.startswith("postgres://"):
            db_url = "postgresql://" + db_url[len("postgres://"):]
            object.__setattr__(self, "DATABASE_URL", db_url)

        if self.IS_VERCEL:
            # Serverless bundle filesystem is read-only outside /tmp.
            if not db_url or db_url.startswith("sqlite:///./") or db_url == "sqlite:///upi_shield.db":
                object.__setattr__(self, "DATABASE_URL", "sqlite:////tmp/upi_shield.db")
                print(
                    "[UPI SHIELD] Vercel serverless detected with relative/empty SQLite DATABASE_URL — "
                    "using ephemeral /tmp/upi_shield.db. Configure a managed PostgreSQL DATABASE_URL for persistent data."
                )

            if "UPLOAD_DIR" not in os.environ:
                object.__setattr__(self, "UPLOAD_DIR", "/tmp/uploads")

            # Keep uploads safely below Vercel Functions' 4.5 MB request payload ceiling.
            if self.MAX_UPLOAD_BYTES > 4 * 1024 * 1024:
                object.__setattr__(self, "MAX_UPLOAD_BYTES", 4 * 1024 * 1024)

            # Vercel serves deployments over HTTPS by default.
            if "COOKIE_SECURE" not in os.environ:
                object.__setattr__(self, "COOKIE_SECURE", True)

            # Allow same-deployment Vercel preview/production origins without wildcard "*".
            extra_origins = []
            for env_key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
                host = os.getenv(env_key, "").strip().removeprefix("https://").removeprefix("http://").rstrip("/")
                if host:
                    extra_origins.append(f"https://{host}")
            if extra_origins:
                merged = list(dict.fromkeys([*self.CORS_ORIGINS, *extra_origins]))
                object.__setattr__(self, "CORS_ORIGINS", merged)


settings = Settings()
settings.apply_runtime_defaults()
settings.resolve_secret_key()
if settings.is_production:
    settings.EXPOSE_DEV_RESET_TOKEN = False
