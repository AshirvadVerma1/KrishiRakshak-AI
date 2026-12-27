# Architecture
    React app  --/api-->  FastAPI  -->  SQLite (default) or PostgreSQL
                             |-- Open-Meteo (forecast, modelled soil moisture, geocoding)
                             |-- NASA POWER (90-day history)
                             |-- Cloud LLM providers (optional)

`backend/app`: `api/` routes, `agents/` orchestrator, `services/` weather, soil, plant, risk, alerts, `models/`, `schemas/`, `security/`.

## Agents
Crop, Weather, Soil, Plant vision, Irrigation, Market, Farm risk, Farmer assistant. The orchestrator picks agents by English/Hindi keywords in the question; crop, risk and assistant always run. Only Plant vision, photo OCR and Assistant call an LLM.

LangGraph, Ollama, Hugging Face and PyTorch from the original plan are not used (no local model, by request).

## Roles
Farmers log in with mobile + password, admins with email + password, on separate pages and endpoints. A token carries its role; the other role's API returns 403. Admins cannot self-register.
