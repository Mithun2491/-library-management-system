from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import utc_now
from app.core.security import create_access_token, create_refresh_token, hash_password, validate_token_type, verify_password
from app.models.user import MembershipCategory, User, UserRole


def register_member(db: Session, *, email: str, password: str, membership_category: MembershipCategory) -> User:
    existing_user = db.scalar(select(User).where(User.email == email))
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(
        email=email,
        password_hash=hash_password(password),
        role=UserRole.MEMBER,
        membership_category=membership_category,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def verify_email(db: Session, *, email: str, code: str) -> User:
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == email, User.is_deleted.is_(False)))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if code != settings.verify_email_code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code")
    user.is_email_verified = True
    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, *, email: str, password: str) -> dict[str, str]:
    user = db.scalar(select(User).where(User.email == email, User.is_deleted.is_(False)))
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user.last_login_at = utc_now()
    db.commit()
    return {
        "access_token": create_access_token(str(user.id)),
        "refresh_token": create_refresh_token(str(user.id)),
    }


def refresh_access_token(refresh_token: str) -> str:
    try:
        payload = validate_token_type(refresh_token, "refresh")
        subject = payload["sub"]
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc
    return create_access_token(str(subject))
