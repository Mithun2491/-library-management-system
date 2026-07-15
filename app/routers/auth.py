from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.user import EmailVerifyRequest, LoginRequest, TokenPair, TokenRefreshRequest, UserRead, UserRegister
from app.services.auth_service import login_user, refresh_access_token, register_member, verify_email


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    return register_member(db, email=payload.email, password=payload.password, membership_category=payload.membership_category)


@router.post("/verify-email", response_model=UserRead)
def verify_email_route(payload: EmailVerifyRequest, db: Session = Depends(get_db)):
    return verify_email(db, email=payload.email, code=payload.code)


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return login_user(db, email=payload.email, password=payload.password)


@router.post("/refresh")
def refresh(payload: TokenRefreshRequest):
    return {"access_token": refresh_access_token(payload.refresh_token), "token_type": "bearer"}


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return current_user
