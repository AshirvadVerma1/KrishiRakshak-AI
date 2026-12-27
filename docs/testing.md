# Testing
`cd backend && python -m pytest` : 12 tests covering role separation, farm ownership, login rate limit, dashboard and risks, weather failure, routing, Hindi/English answers, soil text and PDF extraction, image checks and uncertainty, admin actions, export and delete.

Also checked once: a browser walkthrough of farmer signup, farm, soil, irrigation, report, filters, CSV, ask, Hindi, mobile width, and admin login, prices and overview, with no console errors.

Not tested: real Open-Meteo / NASA POWER / AI provider responses, PostgreSQL, Docker, voice input and output, real soil report scans, plant accuracy, load.
