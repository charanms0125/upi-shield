from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.audit import create_notification, log_audit_event
from app.core.config import settings
from app.core.rate_limiter import get_client_ip, rate_limit
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_reset_token,
    get_password_hash,
    hash_reset_token,
    needs_password_rehash,
    validate_password_strength,
    verify_password,
)
from app.database.models import PasswordResetToken, User
from app.database.mongodb import mongo_manager
from app.database.session import get_db
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    Token,
    UserCreate,
    UserLogin,
    UserOut,
    UserUpdate,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def _extract_token(request: Request, bearer_token: Optional[str]) -> Optional[str]:
    if bearer_token:
        return bearer_token
    return request.cookies.get(settings.AUTH_COOKIE_NAME)


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.AUTH_COOKIE_NAME, path="/")


def get_current_user(
    request: Request,
    bearer_token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required or session expired.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = _extract_token(request, bearer_token)
    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    if not payload:
        raise credentials_exception

    email = payload.get("sub")
    token_version = payload.get("tv", 0)
    if not email:
        raise credentials_exception

    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_active:
        raise credentials_exception
    if int(token_version) != int(user.token_version or 0):
        raise credentials_exception
    return user


def get_optional_user(
    request: Request,
    bearer_token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    token = _extract_token(request, bearer_token)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    email = payload.get("sub")
    token_version = payload.get("tv", 0)
    if not email:
        return None
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.is_active:
        return None
    if int(token_version) != int(user.token_version or 0):
        return None
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user


def _authenticate_and_issue(
    email: str,
    password: str,
    request: Request,
    response: Response,
    db: Session,
) -> Token:
    clean_email = email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    if not user or not verify_password(password, user.hashed_password):
        log_audit_event(
            db,
            action="AUTH_LOGIN_FAILED",
            actor_email=clean_email,
            target_type="USER",
            details={"reason": "invalid_credentials"},
            ip_address=get_client_ip(request),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    # Upgrade legacy static-salt PBKDF2 hash seamlessly to bcrypt upon valid login
    if needs_password_rehash(user.hashed_password):
        user.hashed_password = get_password_hash(password)
    user.last_login_at = datetime.utcnow()
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.email,
        user_id=user.id,
        role=user.role,
        token_version=user.token_version or 0,
    )
    _set_auth_cookie(response, token)
    log_audit_event(
        db,
        action="AUTH_LOGIN_SUCCESS",
        actor=user,
        target_type="USER",
        target_id=user.id,
        ip_address=get_client_ip(request),
    )
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth_register", max_requests=10, window_seconds=60))],
)
def register_user(
    user_in: UserCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    clean_email = user_in.email.strip().lower()
    existing = db.query(User).filter(User.email == clean_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    pw_errors = validate_password_strength(user_in.password)
    if pw_errors:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=" ".join(pw_errors))

    # SECURITY: Public registration ALWAYS assigns standard 'user' role (never admin!).
    new_user = User(
        email=clean_email,
        full_name=(user_in.full_name or clean_email.split("@")[0]).strip()[:120],
        phone_number=user_in.phone_number.strip()[:30] if user_in.phone_number else None,
        hashed_password=get_password_hash(user_in.password),
        role="user",
        is_active=True,
        token_version=0,
        is_demo=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    mongo_manager.record_user(
        {
            "id": new_user.id,
            "email": new_user.email,
            "full_name": new_user.full_name,
            "role": new_user.role,
            "is_active": new_user.is_active,
            "created_at": new_user.created_at,
        }
    )

    create_notification(
        db,
        user_id=new_user.id,
        title="Welcome to UPI SHIELD",
        message="Your account is secured. Never share your UPI PIN, OTP, or banking password.",
        severity="INFO",
        related_type="AUTH",
    )
    log_audit_event(
        db,
        action="AUTH_REGISTER",
        actor=new_user,
        target_type="USER",
        target_id=new_user.id,
        ip_address=get_client_ip(request),
    )

    token = create_access_token(
        subject=new_user.email,
        user_id=new_user.id,
        role=new_user.role,
        token_version=0,
    )
    _set_auth_cookie(response, token)
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(new_user))


@router.post(
    "/login",
    response_model=Token,
    dependencies=[Depends(rate_limit("auth_login", max_requests=15, window_seconds=60))],
)
def login_user(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return _authenticate_and_issue(form_data.username, form_data.password, request, response, db)


@router.post(
    "/login/json",
    response_model=Token,
    dependencies=[Depends(rate_limit("auth_login", max_requests=15, window_seconds=60))],
)
def login_user_json(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    return _authenticate_and_issue(payload.email, payload.password, request, response, db)


@router.post("/logout")
def logout_user(
    request: Request,
    response: Response,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if current_user is not None:
        current_user.token_version = int(current_user.token_version or 0) + 1
        db.commit()
        log_audit_event(
            db,
            action="AUTH_LOGOUT",
            actor=current_user,
            target_type="USER",
            target_id=current_user.id,
            ip_address=get_client_ip(request),
        )
    _clear_auth_cookie(response)
    return {"status": "ok", "message": "Signed out and active tokens revoked."}


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit("auth_forgot", max_requests=6, window_seconds=300))],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    clean_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    generic_response = {
        "status": "ok",
        "message": (
            "If an account exists for that email address, a password reset instruction has been generated."
        ),
        "email_delivery": "not_configured",
    }

    if not user or not user.is_active:
        return generic_response

    raw_token = generate_reset_token()
    token_row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(raw_token),
        expires_at=datetime.utcnow() + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES),
    )
    db.add(token_row)
    db.commit()

    log_audit_event(
        db,
        action="AUTH_PASSWORD_RESET_REQUESTED",
        actor=user,
        target_type="USER",
        target_id=user.id,
        ip_address=get_client_ip(request),
    )

    if settings.EXPOSE_DEV_RESET_TOKEN and not settings.is_production:
        generic_response["dev_reset_token"] = raw_token
        generic_response["dev_note"] = (
            "Development mode only: SMTP is not configured, so the one-time reset token is returned here. "
            "In production this field is disabled."
        )
    return generic_response


@router.post(
    "/reset-password",
    dependencies=[Depends(rate_limit("auth_reset", max_requests=10, window_seconds=300))],
)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    pw_errors = validate_password_strength(payload.new_password)
    if pw_errors:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=" ".join(pw_errors))

    token_hash = hash_reset_token(payload.token.strip())
    token_row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()
    if not token_row or token_row.used_at is not None or token_row.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user = db.query(User).filter(User.id == token_row.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unable to reset password for this account.")

    user.hashed_password = get_password_hash(payload.new_password)
    user.token_version = int(user.token_version or 0) + 1
    token_row.used_at = datetime.utcnow()
    db.commit()

    _clear_auth_cookie(response)
    log_audit_event(
        db,
        action="AUTH_PASSWORD_RESET_COMPLETED",
        actor=user,
        target_type="USER",
        target_id=user.id,
        ip_address=get_client_ip(request),
    )
    return {"status": "ok", "message": "Password updated successfully. Please sign in with your new password."}


@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_profile(
    payload: UserUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    update_fields = payload.model_dump(exclude_unset=True)
    # Explicit allow-list to block privilege escalation
    allowed = {"full_name", "phone_number", "preferred_language", "notify_high_risk", "notify_report_updates"}
    for key, value in update_fields.items():
        if key in allowed:
            setattr(current_user, key, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(current_user)
    log_audit_event(
        db,
        action="USER_PROFILE_UPDATED",
        actor=current_user,
        target_type="USER",
        target_id=current_user.id,
        details={"fields": list(update_fields.keys())},
        ip_address=get_client_ip(request),
    )
    return current_user


@router.post(
    "/change-password",
    response_model=Token,
    dependencies=[Depends(rate_limit("auth_change_pw", max_requests=8, window_seconds=300))],
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must differ from current password.")

    pw_errors = validate_password_strength(payload.new_password)
    if pw_errors:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=" ".join(pw_errors))

    current_user.hashed_password = get_password_hash(payload.new_password)
    current_user.token_version = int(current_user.token_version or 0) + 1
    db.commit()
    db.refresh(current_user)

    token = create_access_token(
        subject=current_user.email,
        user_id=current_user.id,
        role=current_user.role,
        token_version=current_user.token_version,
    )
    _set_auth_cookie(response, token)
    log_audit_event(
        db,
        action="USER_PASSWORD_CHANGED",
        actor=current_user,
        target_type="USER",
        target_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(current_user))
