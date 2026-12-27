# KrishiRakshak AI

Farm decision support for Indian farmers (English and Hindi). `backend/` (FastAPI) and `frontend/` (React, Vite, Tailwind) are separate. **No local AI model is used.**

## Run (only Python 3.10+ is needed)
1. Extract the zip (do not run from inside it).
2. Windows: double-click `start.bat`. Linux/macOS: `./start.sh`.
3. First time it installs packages (internet needed) and asks you to create the admin email and password.
4. The browser opens by itself. Farmer: `/farmer/login`, admin: `/admin/login`. Keep the black window open.

Developers: `dev.bat` gives live reload (needs Node.js 20.19+). After changing the frontend, run `npm run build` in `frontend/` so `start.bat` shows the change.

## Keys
All optional. Without an AI key, risk rules and reports still work; leaf screening and photo OCR do not. Text PDF soil reports are read without a key.

## Deploy
`docker compose up --build` with `POSTGRES_PASSWORD` set (not yet tested). Put HTTPS in front. The frontend can also be hosted separately: set `VITE_API_URL` at build time and `CORS_ORIGINS` on the API.

## Tests
`cd backend && pip install -r requirements-dev.txt && python -m pytest` (network and AI are faked).

## Docs
`docs/`: architecture, API, risk rules, testing, limitations.
