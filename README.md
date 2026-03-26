# NAC Project — Network Access Control with AAA

A containerized Network Access Control (NAC) system built with **FreeRADIUS**, **FastAPI**, **PostgreSQL**, **Redis**, and **Docker Compose**. Implements the full AAA model: Authentication, Authorization, and Accounting.

---

## Technologies

| Component      | Technology              |
|----------------|-------------------------|
| RADIUS Server  | FreeRADIUS 3.x          |
| API Layer      | Python FastAPI          |
| Database       | PostgreSQL 15           |
| Session/Cache  | Redis 7                 |
| Orchestration  | Docker Compose          |

---

## Folder Structure

```
nac-project/
│
├── api/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── database.py
│       ├── main.py
│       ├── models.py
│       ├── schemas.py
│       └── services.py
│
├── db/
│   └── init/
│       ├── 01-schema.sql
│       └── 02-seed.sql
│
├── freeradius/
│   ├── clients.conf
│   ├── mods-enabled/
│   │   └── rest
│   └── sites-enabled/
│       └── default
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Environment Variables

Copy `.env.example` to `.env` before starting:

```bash
cp .env.example .env
```

| Variable              | Default Value                                           | Description                   |
|-----------------------|---------------------------------------------------------|-------------------------------|
| `POSTGRES_DB`         | `radius`                                                | PostgreSQL database name       |
| `POSTGRES_USER`       | `radius`                                                | PostgreSQL username            |
| `POSTGRES_PASSWORD`   | `radiuspass`                                            | PostgreSQL password            |
| `RADIUS_SHARED_SECRET`| `testing123`                                            | Shared secret for FreeRADIUS  |
| `REDIS_URL`           | `redis://nac_redis:6379/0`                              | Redis connection URL           |
| `DATABASE_URL`        | `postgresql://radius:radiuspass@nac_postgres:5432/radius` | SQLAlchemy connection string |

---

## Starting the System

```bash
docker compose up -d
docker compose ps
```

---

## Default Users

| Username    | Password   | Group      | VLAN |
|-------------|------------|------------|------|
| `admin1`    | `Admin123!`| admin      | 10   |
| `employee1` | `Emp123!`  | employee   | 20   |
| `guest1`    | `Guest123!`| guest      | 30   |

---

## API Endpoints

| Method | Endpoint           | Description                        |
|--------|--------------------|------------------------------------|
| GET    | `/`                | Health / root                      |
| POST   | `/auth`            | Authenticate user (returns token)  |
| POST   | `/authorize`       | Return VLAN attributes for user    |
| POST   | `/accounting`      | Handle accounting Start/Stop/Update|
| GET    | `/users`           | List all users                     |
| GET    | `/sessions/active` | List active sessions from Redis    |

---

## Test Commands (PowerShell)

### 1. RADIUS Authentication (correct credentials)
```powershell
docker exec -it nac_freeradius radtest admin1 Admin123! 127.0.0.1 0 testing123
```

### 2. RADIUS Authentication (wrong password)
```powershell
docker exec -it nac_freeradius radtest admin1 WrongPass 127.0.0.1 0 testing123
```

### 3. API Authentication
```powershell
Invoke-RestMethod -Uri http://localhost:8000/auth -Method POST -Body '{"username":"admin1","password":"Admin123!"}' -ContentType "application/json"
```

### 4. Authorization (VLAN lookup)
```powershell
Invoke-RestMethod -Uri http://localhost:8000/authorize -Method POST -Body '{"username":"admin1"}' -ContentType "application/json"
```

### 5. Accounting Start
```powershell
Invoke-RestMethod -Uri http://localhost:8000/accounting -Method POST -Body '{"username":"admin1","nasipaddress":"192.168.1.1","acctstatustype":"Start","acctsessionid":"sess1","acctsessiontime":0,"acctinputoctets":0,"acctoutputoctets":0,"callingstationid":"AA","framedipaddress":"192.168.1.100"}' -ContentType "application/json"
```

### 6. Active Sessions
```powershell
Invoke-RestMethod http://localhost:8000/sessions/active
```

### 7. Rate Limit Test
Repeat the following 5+ times to trigger Redis-based block:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/auth -Method POST -Body '{"username":"admin1","password":"WrongPass"}' -ContentType "application/json"
```

---

## Architecture

```
[NAS Device]
     │
     ▼
[FreeRADIUS]  ──── REST mod ────▶  [FastAPI :8000]
                                        │
                               ┌────────┴────────┐
                               ▼                 ▼
                         [PostgreSQL]          [Redis]
                      (users, groups,      (sessions,
                       accounting)         rate limiting)
```

---

## AAA Flow

1. User request arrives at FreeRADIUS
2. FreeRADIUS forwards auth to FastAPI via REST module
3. FastAPI checks credentials in PostgreSQL
4. `/authorize` returns VLAN attributes based on group membership
5. `/accounting` handles session lifecycle (Start / Interim-Update / Stop)
6. Redis tracks active sessions and failed login attempts (block after 5 failures)
