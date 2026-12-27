"""One-command launcher: needs only Python 3.10+. Serves the built website and the API on one port."""
import hashlib
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
ENV = BACKEND / ".env"
VENV = BACKEND / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def stop(message):
    print(f"\nPROBLEM: {message}")
    sys.exit(1)


def works(python, code):
    try:
        return subprocess.run([str(python), "-c", code], capture_output=True).returncode == 0
    except OSError:
        return False


def prepare_venv():
    if not works(PY, "import pip"):
        print("Step 1/3: creating a private Python environment...")
        if subprocess.run([sys.executable, "-m", "venv", "--clear", str(VENV)]).returncode:
            stop("Could not create the environment. Reinstall Python from python.org.")
    req = BACKEND / "requirements.txt"
    marker = VENV / "installed.txt"
    wanted = hashlib.sha256(req.read_bytes()).hexdigest()
    if marker.exists() and marker.read_text() == wanted and works(PY, "import fastapi, uvicorn, sqlalchemy, jwt, httpx, PIL, pypdf, multipart"):
        return
    print("Step 2/3: installing packages (first time only, needs internet, a few minutes)...")
    if subprocess.run([str(PY), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(req)]).returncode:
        stop("Package install failed. Check your internet connection and run start again. The lines above show the reason.")
    marker.write_text(wanted)


def read_env():
    out = {}
    for line in ENV.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def set_env(key, value):
    text = ENV.read_text(encoding="utf-8-sig")
    line = f"{key}={value}"
    text, found = re.subn(rf"(?m)^{key}=.*$", lambda _: line, text)
    ENV.write_text(text if found else f"{text.rstrip()}\n{line}\n", encoding="utf-8")


def prepare_env():
    if not ENV.exists():
        ENV.write_text((BACKEND / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")
    env = read_env()
    if (BACKEND / "data" / "krishi.db").exists() or env.get("DATABASE_URL"):
        has_admin = works(PY, "import os,sys;os.chdir(sys.argv[0] and r'%s');from app.database.db import Session;from app.models.models import User;sys.exit(0 if Session().query(User).filter(User.role=='admin').first() else 1)" % BACKEND)
        if has_admin:
            return
    email = env.get("ADMIN_EMAIL", "")
    password = env.get("ADMIN_PASSWORD", "")
    if "@" in email and email != "admin@example.com" and len(password) >= 10:
        return
    print("\nCreate your ADMIN login (needed only once).")
    while True:
        email = input("Admin email: ").strip().lower()
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            break
        print("Write a full email, like you@gmail.com")
    while True:
        password = input("Admin password (10 or more characters): ").strip()
        if len(password) >= 10 and '"' not in password:
            break
        print("Too short (or contains a double quote). Try again.")
    set_env("ADMIN_EMAIL", email)
    set_env("ADMIN_PASSWORD", password)


def free_port():
    for port in range(8000, 8020):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    stop("Ports 8000-8019 are all busy. Restart the computer and try again.")


def open_when_ready(url, server):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never send localhost to a proxy
    for _ in range(120):
        if server.poll() is not None:
            return
        try:
            opener.open(url + "/api/health", timeout=2)
            break
        except OSError:
            time.sleep(0.5)
    else:
        print(f"The server is slow. Open {url} yourself in a minute.")
        return
    print(f"\n==============================================\n  Website is running:  {url}\n"
          f"  Farmer login:        {url}/farmer/login\n  Admin login:         {url}/admin/login\n"
          "  Keep this window open. Press Ctrl+C to stop.\n==============================================\n")
    if not os.getenv("NO_BROWSER"):
        webbrowser.open(url)


def main():
    if sys.version_info < (3, 10):
        stop("Python 3.10 or newer is needed. Get it from https://python.org")
    if not (ROOT / "frontend" / "dist" / "index.html").exists():
        stop("The built website is missing (frontend/dist). Extract the full zip again.")
    prepare_venv()
    prepare_env()
    port = free_port()
    print("Step 3/3: starting the website...")
    server = subprocess.Popen([str(PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=BACKEND)
    threading.Thread(target=open_when_ready, args=(f"http://127.0.0.1:{port}", server), daemon=True).start()
    try:
        code = server.wait()
    except KeyboardInterrupt:
        server.terminate()
        return
    if code:
        stop("The server stopped. The lines above show the reason.")


if __name__ == "__main__":
    main()
