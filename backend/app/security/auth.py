import hashlib
import hmac
import secrets
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..config import jwt_secret
from ..database.db import get_db
from ..models.models import User

bearer = HTTPBearer(auto_error=False)


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${dk.hex()}"


def check_password(pw: str, stored: str) -> bool:
    salt, dk = stored.split("$")
    test = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(test.hex(), dk)


def make_token(user: User) -> str:
    hours = 2 if user.role == "admin" else 24
    exp = datetime.now(timezone.utc) + timedelta(hours=hours)
    return jwt.encode({"sub": str(user.id), "role": user.role, "v": user.token_version, "exp": exp}, jwt_secret(), "HS256")


def _require(role: str):
    def dep(cred: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(get_db)) -> User:
        if not cred:
            raise HTTPException(401, "Login required")
        try:
            data = jwt.decode(cred.credentials, jwt_secret(), algorithms=["HS256"])
        except jwt.PyJWTError:
            raise HTTPException(401, "Session expired, log in again")
        user = db.get(User, int(data["sub"]))
        if not user or not user.active or user.token_version != data.get("v"):
            raise HTTPException(401, "Session no longer valid")
        if user.role != role:
            raise HTTPException(403, f"This area is only for {role}s")
        return user

    return dep


require_farmer = _require("farmer")
require_admin = _require("admin")

_hits: dict[str, list] = defaultdict(list)


def rate_limit(key: str, limit: int, seconds: int):
    """In-memory, per process. Use a shared store if you run several workers."""
    t = time.monotonic()
    _hits[key] = [x for x in _hits[key] if t - x < seconds]
    if len(_hits[key]) >= limit:
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    _hits[key].append(t)
