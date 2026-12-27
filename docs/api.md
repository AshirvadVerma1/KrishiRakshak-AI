# API
Interactive docs: http://localhost:8000/docs

- `POST /api/auth/farmer/register|login`, `POST /api/auth/admin/login`
- Farmer: `/api/farmer/geocode`, `/farms` (GET, POST), `/farms/{id}` (PUT, DELETE), `/farms/{id}/dashboard`, `/soil/extract`, `/soil`, `/irrigation`, `/observations`, `/scan`, `/ask`, `/alerts/{id}/read`, `/export`, `DELETE /account`
- Admin: `/api/admin/stats`, `/farmers`, `/farmers/{id}/toggle`, `/thresholds`, `/prices`, `/prices/csv`, `/audit`
