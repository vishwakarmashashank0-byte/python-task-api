# Python Task API

An advanced-level **learning project** — I am currently learning backend development, so this is honest practice code, not a production service. Data is in memory and resets on restart.

## Features

- JWT auth concept: `POST /api/auth/login` issues an HS256 token; writes require `Authorization: Bearer <token>`
- Validation: title 3–100 chars, `done` boolean, `priority` in `low|medium|high` (422 with details)
- Pagination & search: `GET /api/tasks?q=learn&page=1&limit=5&done=false`
- Consistent error handling: `{ "error": { "code", "message", "details" } }`
- Frontend UI in [`frontend/index.html`](frontend/index.html): login, search, pagination, add/delete
- Tests in [`tests/test_app.py`](tests/test_app.py)

## Architecture

```
frontend/index.html --fetch + Bearer JWT--> app.py (stdlib http.server)
                                              |- sign_jwt / verify_jwt (hmac)
                                              |- validate_task()
                                              |- in-memory TASKS (swap for a DB later)
```

## Run

```bash
python app.py
# http://localhost:8000/health
```

Demo login: `demo@example.com` / `demo1234`. Set `JWT_SECRET` and `PORT` via environment in real deployments.

## API

| Method | Path | Auth |
|---|---|---|
| GET | `/health` | No |
| POST | `/api/auth/login` | No |
| GET | `/api/tasks?q=&page=&limit=&done=` | No |
| GET | `/api/tasks/{id}` | No |
| POST | `/api/tasks` | Yes |
| PUT | `/api/tasks/{id}` | Yes |
| DELETE | `/api/tasks/{id}` | Yes |

## Tests

```bash
python -m unittest tests/test_app.py
```

## Learning next

- FastAPI/Flask, hashed passwords, database persistence
- Refresh tokens, rate limiting, deployment with HTTPS

Part of my [backend-learning-projects](https://github.com/vishwakarmashashank0-byte/backend-learning-projects) series.
