import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from .api import admin, auth, farmer
from .config import CORS_ORIGINS, ROOT
from .database.db import Base, Session, engine
from .models.models import User
from .security.auth import hash_password


def seed_admin():
    email, pw = os.getenv("ADMIN_EMAIL", "").strip().lower(), os.getenv("ADMIN_PASSWORD", "")
    with Session() as db:
        if db.scalar(select(User).where(User.role == "admin")):
            return
        if email and len(pw) >= 10:
            db.add(User(role="admin", login=email, name="Admin", password_hash=hash_password(pw)))
            db.commit()
        else:
            print("[setup] No admin yet. Set ADMIN_EMAIL and ADMIN_PASSWORD (10+ characters) in backend/.env and restart.")


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    seed_admin()
    yield


app = FastAPI(title="KrishiRakshak AI API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request, call_next):
    res = await call_next(request)
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    return res


@app.get("/api/health")
def health():
    return {"status": "ok"}


for r in (auth.router, farmer.router, admin.router):
    app.include_router(r)

# In production the built frontend can be served by this same process (see Dockerfile).
DIST = Path(os.getenv("FRONTEND_DIST") or ROOT.parent / "frontend" / "dist")
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        target = (DIST / path).resolve()
        if path and target.is_file() and target.is_relative_to(DIST.resolve()):
            return FileResponse(target)
        if path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(404, "Not found")
        return FileResponse(DIST / "index.html")
