from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from ..database.db import get_db
from ..models.models import Audit, User
from ..schemas.schemas import AdminLogin, FarmerLogin, Register
from ..security.auth import check_password, hash_password, make_token, rate_limit

router = APIRouter(prefix="/api/auth", tags=["auth"])


def session(user):
    return {"token": make_token(user), "role": user.role, "name": user.name}


@router.post("/farmer/register", status_code=201)
def register(body: Register, request: Request, db=Depends(get_db)):
    rate_limit(f"reg:{request.client.host}", 10, 3600)
    if db.scalar(select(User).where(User.login == body.mobile)):
        raise HTTPException(409, "This mobile number is already registered")
    user = User(role="farmer", login=body.mobile, name=body.name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return session(user)


def _login(db, request, login, password, role):
    rate_limit(f"login:{role}:{request.client.host}:{login}", 6, 300)
    user = db.scalar(select(User).where(User.login == login, User.role == role))
    if not user or not user.active or not check_password(password, user.password_hash):
        db.add(Audit(actor=login[:120], action=f"{role}_login_failed", detail=request.client.host))
        db.commit()
        raise HTTPException(401, "Wrong login or password")
    db.add(Audit(actor=login, action=f"{role}_login", detail=request.client.host))
    db.commit()
    return session(user)


@router.post("/farmer/login")
def farmer_login(body: FarmerLogin, request: Request, db=Depends(get_db)):
    return _login(db, request, body.mobile, body.password, "farmer")


@router.post("/admin/login")
def admin_login(body: AdminLogin, request: Request, db=Depends(get_db)):
    return _login(db, request, body.email.strip().lower(), body.password, "admin")
