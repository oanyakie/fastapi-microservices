# FastAPI Microservices Template

Production-ready API boilerplate built with **FastAPI**, **PostgreSQL**, **SQLAlchemy (async)**, **Alembic**, **JWT**, and **Docker Compose**. Routes traffic through an **Nginx** reverse proxy.

---

## Architecture

```
Client
  │
  ▼
Nginx Gateway  (:80)
  ├── /api/v1/auth/*  ──▶  Auth Service  (:8000)  ──▶  auth-db  (Postgres)
  └── /api/v1/users/* ──▶  User Service  (:8001)  ──▶  user-db  (Postgres)
```

Each service is independently containerised with its own database and Alembic migration history. JWT tokens are issued by the Auth Service and validated locally inside every downstream service (no inter-service calls on the hot path).

---

## Services

### Auth Service (`/api/v1/auth`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/register` | — | Create a new account |
| POST | `/login` | — | Obtain access + refresh tokens |
| POST | `/refresh` | — | Exchange a refresh token for new tokens |
| GET | `/me` | Bearer | Return the current user's profile |

### User Service (`/api/v1/users`)

| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/me/profile` | any | Get own profile |
| POST | `/me/profile` | any | Create own profile |
| PATCH | `/me/profile` | any | Update own profile |
| GET | `/` | admin / moderator | List all profiles |
| GET | `/{id}` | admin / moderator | Get profile by ID |
| DELETE | `/{id}` | admin | Delete a profile |

---

## Roles (RBAC)

Roles are embedded in the JWT payload and checked by each service independently.

| Role | Permissions |
|------|-------------|
| `user` | Own profile CRUD |
| `moderator` | Read all profiles |
| `admin` | Full access |

---

## Quick Start

### Prerequisites

- Docker ≥ 24 and Docker Compose v2
- `make` (optional but handy)

### 1. Clone & configure

```bash
git clone <your-repo>
cd microservice-template
cp .env.example .env
```

Open `.env` and set a strong `JWT_SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the output as the value of `JWT_SECRET_KEY` in `.env`.

### 2. Build & start

```bash
docker compose up --build
```

All services start with health checks. Nginx waits for both application containers to be healthy before accepting traffic.

### 3. Run migrations

Open a second terminal while the stack is running:

```bash
# Auth Service migrations
docker compose exec auth-service alembic upgrade head

# User Service migrations
docker compose exec user-service alembic upgrade head
```

### 4. Try it out

The API is available at `http://localhost:80`.

```bash
# Register
curl -X POST http://localhost/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"secret123","full_name":"Alice"}'

# Login
curl -X POST http://localhost/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"secret123"}'

# Use the returned access_token
curl http://localhost/api/v1/auth/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0YjI4YTRhYy05NjNjLTRmN2QtOGVkOS1lYmJjMzZiZGY4MGIiLCJlbWFpbCI6ImFsaWNlQGV4YW1wbGUuY29tIiwicm9sZSI6InVzZXIiLCJ0eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzc1MzI3MDExfQ.KhK0-sFmppHwPK6BeI0647fTbTsiS4vF0K8v10jNp8Y"

# Create a user profile
curl -X POST http://localhost/api/v1/users/me/profile \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"bio":"Hello world","location":"London"}'
```

Interactive API docs are served by each service directly (bypass Nginx):

- Auth Service: http://localhost:8000/docs *(requires direct port exposure or `docker compose exec`)*
- User Service: http://localhost:8001/docs

---

## Development

### Running a service locally (without Docker)

```bash
cd auth-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Copy and fill in env vars
cp ../.env.example .env
# Edit DATABASE_URL to point to a local Postgres instance

uvicorn app.main:app --reload --port 8000
```

### Creating a new Alembic migration

```bash
docker compose exec auth-service alembic revision --autogenerate -m "add column foo"
docker compose exec auth-service alembic upgrade head
```

---

## Project Structure

```
.
├── docker-compose.yml
├── .env.example
├── .gitignore
├── nginx/
│   ├── Dockerfile
│   └── nginx.conf
├── auth-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── 001_initial_users_table.py
│   └── app/
│       ├── main.py           # FastAPI app + lifespan
│       ├── config.py         # Pydantic settings
│       ├── database.py       # Async SQLAlchemy engine + session
│       ├── dependencies.py   # JWT guard + RBAC factory
│       ├── models/user.py    # User ORM model
│       ├── schemas/auth.py   # Request / response schemas
│       ├── services/auth.py  # Hashing, token creation, user CRUD
│       └── routers/auth.py   # Route handlers
└── user-service/
    ├── Dockerfile
    ├── requirements.txt
    ├── alembic.ini
    ├── alembic/
    │   ├── env.py
    │   ├── script.py.mako
    │   └── versions/
    │       └── 001_initial_profiles_table.py
    └── app/
        ├── main.py
        ├── config.py
        ├── database.py
        ├── dependencies.py   # Stateless JWT validation (no DB call)
        ├── models/profile.py
        ├── schemas/profile.py
        ├── services/profile.py
        └── routers/users.py
```

---

## Adding a New Service

1. Copy `user-service/` as a starting point.
2. Add a new `<name>-db` Postgres service in `docker-compose.yml`.
3. Add the new app service with its `DATABASE_URL` env var.
4. Add a new `upstream` block and `location` block in `nginx/nginx.conf`.
5. Run `alembic upgrade head` for the new service.

---

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET_KEY` | **required** | Shared secret for signing JWTs |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `AUTH_DB_USER` | `authuser` | Auth DB username |
| `AUTH_DB_PASSWORD` | `authpassword` | Auth DB password |
| `AUTH_DB_NAME` | `authdb` | Auth DB database name |
| `USER_DB_USER` | `useruser` | User DB username |
| `USER_DB_PASSWORD` | `userpassword` | User DB database name |
| `USER_DB_NAME` | `userdb` | User DB database name |
| `GATEWAY_PORT` | `80` | Host port for the Nginx gateway |
| `DEBUG` | `false` | Enable SQLAlchemy query logging |
