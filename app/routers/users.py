from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.audit_log import AuditLog
from app.models.user import User, UserRole
from app.schemas.user import UserRead, UserSuspendRequest
from app.services.audit_service import log_admin_action


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_role(UserRole.ADMIN))])


@router.get("/users", response_model=list[UserRead])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).where(User.is_deleted.is_(False)).order_by(User.id)).all()


@router.patch("/users/{user_id}/suspend", response_model=UserRead)
def suspend_user(user_id: int, payload: UserSuspendRequest, db: Session = Depends(get_db), admin: User = Depends(require_role(UserRole.ADMIN))):
    user = db.get(User, user_id)
    if not user or user.is_deleted:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="User not found")
    user.is_suspended = payload.is_suspended
    log_admin_action(
        db,
        admin_id=admin.id,
        action="MEMBER_SUSPENDED" if payload.is_suspended else "MEMBER_UNSUSPENDED",
        entity_type="User",
        entity_id=user.id,
        details={"is_suspended": payload.is_suspended},
    )
    db.commit()
    db.refresh(user)
    return user


@router.get("/audit-log")
def audit_log(db: Session = Depends(get_db)):
    return db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())).all()
