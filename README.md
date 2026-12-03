# ServiceHub — Service Booking & Order Management System

A full-stack app where customers book home services (cleaning, AC repair, plumbing...) and admins manage the services and move bookings through their life cycle.

🎬 **Demo video:** [Watch on Google Drive](https://drive.google.com/file/d/13X-PY4GM3iiPc9pH5mlG-lO5Z23y-hyH/view?usp=drive_link)

🌐 **Live app:** https://servicehub-web-riyaz53.onrender.com · **API docs:** https://servicehub-api-riyaz53.onrender.com/docs
(Hosted on Render's free plan: the first visit after a quiet period can take about a minute while the server wakes up. Use the [demo accounts](#demo-accounts) to log in.)

**Stack:** FastAPI · SQLAlchemy 2 · Alembic · Pydantic · PostgreSQL 16 · JWT · Next.js 16 · TypeScript · Tailwind CSS · Docker Compose · pytest

![Admin bookings](docs/screenshots/13-admin-bookings.png)

---

## Contents
1. [Features](#features)
2. [Quick start (Docker)](#quick-start-docker)
3. [Demo accounts](#demo-accounts)
4. [Running without Docker](#running-without-docker)
5. [Environment variables](#environment-variables)
6. [Architecture](#architecture)
7. [Database design](#database-design)
8. [API overview](#api-overview)
9. [Business rules](#business-rules)
10. [Handling concurrent bookings](#handling-concurrent-bookings)
11. [Testing](#testing)
12. [Screenshots](#screenshots)
13. [Assumptions and trade-offs](#assumptions-and-trade-offs)
14. [What I would add next](#what-i-would-add-next)

---

## Features

**Customer**
- Register and log in (JWT)
- Browse services with search, price filter, sorting and pagination
- Book a service for a date and time (business hours, Nepal time)
- See own bookings, filter by status, view details
- Cancel a booking while it is still pending/confirmed and has not started
- Dashboard with booking counts

**Admin**
- Create, edit, deactivate and re-activate services (price, duration, availability)
- See all bookings with filters (status, service, date range) and sorting
- Change booking status following fixed rules (state machine)
- See all users with their booking count
- Dashboard with totals, today's bookings, upcoming bookings and counts by status

**General**
- Role based access control on every endpoint (Customer / Admin)
- Double booking prevented, also under simultaneous requests (row lock)
- One error format for every error: `{"detail": "..."}`
- Request validation with Pydantic, constraints in the database as well
- Logging of important actions and of unexpected errors
- Loading, error and empty states on every page; responsive layout
- 69 automated backend tests, including a concurrency test
- Everything starts with one `docker compose up`

---

## Quick start (Docker)

You only need **Docker Desktop**.

```bash
git clone https://github.com/Riyaz53/Service-booking-and-Order-management-system.git
cd Service-booking-and-Order-management-system

cp .env.example .env        # Windows PowerShell: copy .env.example .env
# (optional) change POSTGRES_PASSWORD and SECRET_KEY in .env

docker compose up --build
```

When it starts, the backend runs the database migrations and the seed script by itself.

| What | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |
| PostgreSQL (from your machine) | `localhost:5433` |

> The database is published on port **5433** so it does not clash with a PostgreSQL already installed on 5432.

Useful commands:
```bash
docker compose ps                 # status of the 3 containers
docker compose logs -f backend    # backend logs
docker compose down               # stop (data is kept)
docker compose down -v            # stop and delete the database data
```

---

## Demo accounts

Created by `backend/scripts/seed.py`:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `Admin@123` |
| Customer | `customer@example.com` | `Customer@123` |

The seed also adds 6 sample services. New users can register from the UI; they are always created as customers.

---

## Running without Docker

Requirements: Python 3.11+, Node.js 20+, and a PostgreSQL database (the easiest is `docker compose up -d db`).

**Backend**
```bash
cd backend
python -m venv venv
venv\Scripts\activate             # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head              # create the tables
python -m scripts.seed            # admin, demo customer, sample services
uvicorn app.main:app --reload     # http://localhost:8000/docs
```
The backend reads the `.env` file in the project root.

**Frontend**
```bash
cd frontend
npm install
npm run dev                       # http://localhost:3000
```

---

## Environment variables

All settings are in `.env` (copy from `.env.example`). The real `.env` is never committed.

| Variable | Example | Meaning |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `booking_user` / ... / `booking_db` | Database created by the Postgres container |
| `DATABASE_URL` | `postgresql+psycopg2://booking_user:change_me@localhost:5433/booking_db` | Used when running the backend outside Docker |
| `SECRET_KEY` | long random string | Signs JWT tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:3000` | Frontend origins allowed to call the API |
| `LOG_LEVEL` | `INFO` | Logging level |
| `BUSINESS_TIMEZONE` | `Asia/Kathmandu` | Time zone for business hours |
| `BUSINESS_OPEN_HOUR` / `BUSINESS_CLOSE_HOUR` | `9` / `18` | Bookings must start and end inside these hours |
| `MAX_DAYS_AHEAD` | `60` | How far ahead a booking can be made |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | API address used by the browser |

Generate a secret key with: `python -c "import secrets; print(secrets.token_hex(32))"`

---

## Architecture

```
Browser (Next.js)  ──HTTP + JWT──►  FastAPI  ──SQLAlchemy──►  PostgreSQL
```

The backend is split into layers. Each layer has one job and only calls the layer below it.

| Layer | Folder | Job |
|---|---|---|
| Routers | `backend/app/routers/` | HTTP only: read the request, check login/role, call a service, return the response |
| Services | `backend/app/services/` | Business rules and database queries (no HTTP code) |
| Models | `backend/app/models/` | SQLAlchemy tables |
| Schemas | `backend/app/schemas/` | Pydantic shapes for requests and responses |
| Core | `backend/app/core/` | Settings, DB session, password hashing + JWT, custom errors, logging |
| Dependencies | `backend/app/dependencies.py` | `get_current_user`, `require_admin`, `require_customer`, pagination |

```
backend/
  app/        main.py, dependencies.py, core/, models/, schemas/, services/, routers/
  alembic/    database migrations
  scripts/    seed.py
  tests/      pytest tests
frontend/src/
  app/        one folder per page (App Router)
  components/ reusable UI (buttons, inputs, badges, pagination, navbar, protected route...)
  lib/        api.ts (all API calls), auth-context.tsx, use-api.ts, format.ts
  types/      TypeScript types matching the API
docs/
  DESIGN.md   design decisions, schema, API design
```

**Request flow example — creating a booking**
1. `POST /api/v1/bookings` with `Authorization: Bearer <token>`
2. `require_customer` checks the token, loads the user and checks the role (401 / 403)
3. Pydantic validates the body (422 on bad format)
4. `booking_service.create_booking` locks the service row, checks the time rules and overlaps, saves the booking
5. Errors raised by services (`NotFoundError`, `ConflictError`...) are turned into `{"detail": "..."}` by one central handler

**Frontend**
- `lib/api.ts` is the only place that calls the backend. It adds the token, turns error responses into readable messages, and logs the user out on a 401.
- `lib/auth-context.tsx` keeps the logged-in user for the whole app.
- `ProtectedRoute` redirects users who are not logged in or have the wrong role. This is for user experience only — the backend checks every request.

More detail in [docs/DESIGN.md](docs/DESIGN.md).

---

## Database design

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : "makes"
    SERVICES ||--o{ BOOKINGS : "is booked in"

    USERS {
        int id PK
        string full_name
        string email UK
        string hashed_password
        enum role "CUSTOMER | ADMIN"
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }
    SERVICES {
        int id PK
        string name UK
        text description
        numeric price "10,2 and >= 0"
        int duration_minutes "> 0"
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }
    BOOKINGS {
        int id PK
        int user_id FK
        int service_id FK
        timestamptz start_time
        timestamptz end_time "> start_time"
        enum status "PENDING..CANCELLED"
        text notes
        numeric price_at_booking
        timestamptz created_at
        timestamptz updated_at
    }
```

- One user has many bookings, one service has many bookings.
- Foreign keys use `ON DELETE RESTRICT`: a user or service with bookings cannot be deleted. Services are **soft deleted** (`is_active = false`) so old bookings keep their history.
- `price_at_booking` keeps the price the customer agreed to, even if the admin changes the price later.
- Money is `NUMERIC(10,2)`, never float. Times are `timestamptz`, stored in UTC.
- CHECK constraints: price ≥ 0, duration > 0, end_time > start_time. UNIQUE: user email, service name.
- Indexes: `users.email`, `bookings.user_id`, `bookings.service_id`, `bookings.status`, `bookings.start_time`.
- Schema changes go through Alembic migrations (`backend/alembic/versions/`).

---

## API overview

Full interactive docs: **http://localhost:8000/docs**. All routes are under `/api/v1`.

| Method | Path | Who | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Create a customer account |
| POST | `/auth/login` | Public | Get a JWT access token |
| GET | `/auth/me` | Logged in | Current user |
| GET | `/services` | Public | Active services (search, `min_price`, `max_price`, `sort_by`, `order`, `page`, `size`) |
| GET | `/services/{id}` | Public | One active service |
| POST | `/services` | Admin | Create a service |
| PATCH | `/services/{id}` | Admin | Update some fields |
| DELETE | `/services/{id}` | Admin | Deactivate (soft delete) |
| POST | `/bookings` | Customer | Book a service |
| GET | `/bookings/me` | Customer | Own bookings (filter by status, paginated) |
| GET | `/bookings/{id}` | Owner or admin | Booking details |
| POST | `/bookings/{id}/cancel` | Customer (owner) | Cancel own booking |
| GET | `/admin/services` | Admin | All services, including inactive |
| GET | `/admin/bookings` | Admin | All bookings (status, service, date range, sort) |
| PATCH | `/admin/bookings/{id}/status` | Admin | Change booking status |
| GET | `/admin/users` | Admin | Users with booking count |
| GET | `/admin/stats` | Admin | Dashboard numbers |
| GET | `/health` | Public | API + database check |

**Example — create a booking**
```http
POST /api/v1/bookings
Authorization: Bearer <token>
Content-Type: application/json

{ "service_id": 2, "start_time": "2026-12-10T10:00:00+05:45", "notes": "Please call before arriving" }
```
```json
201 Created
{
  "id": 31, "status": "PENDING",
  "start_time": "2026-12-10T04:15:00Z", "end_time": "2026-12-10T05:15:00Z",
  "price_at_booking": "599.00", "notes": "Please call before arriving",
  "service": { "id": 2, "name": "AC Repair & Service", "duration_minutes": 60 },
  "user": { "id": 2, "full_name": "Demo Customer", "email": "customer@example.com" },
  "created_at": "...", "updated_at": "..."
}
```

**Lists** always return `{ "items": [...], "total": 13, "page": 1, "size": 10, "pages": 2 }`.

**Errors** always return `{ "detail": "message" }`:

| Code | When |
|---|---|
| 400 | Valid format but breaks a rule (time in the past, outside business hours) |
| 401 | Not logged in, invalid or expired token |
| 403 | Logged in but wrong role |
| 404 | Not found — also used for another customer's booking, so its existence is not revealed |
| 409 | Conflict: email/name taken, time slot booked, invalid status change |
| 422 | Wrong request format (Pydantic validation) |
| 500 | Unexpected error (details only in the logs) |

---

## Business rules

**Booking time**
- Must be in the future and at most 60 days ahead.
- Must start and **end** between 09:00 and 18:00 Nepal time (Asia/Kathmandu, UTC+5:45).
- `end_time = start_time + service duration`.
- The same service cannot have two overlapping bookings (cancelled bookings don't count). Back-to-back bookings are allowed.
- Only active services can be booked.

**Status life cycle**
```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> CONFIRMED
    PENDING --> CANCELLED
    CONFIRMED --> IN_PROGRESS
    CONFIRMED --> CANCELLED
    IN_PROGRESS --> COMPLETED
    COMPLETED --> [*]
    CANCELLED --> [*]
```
- The allowed changes are one dictionary (`ALLOWED_TRANSITIONS` in `booking_service.py`). Anything else returns 409.
- COMPLETED and CANCELLED are final. Reopening is not allowed; the customer makes a new booking.

**Who can do what**
- Customers see and cancel **only their own** bookings. The user always comes from the JWT, never from the request.
- Customers can cancel only PENDING or CONFIRMED bookings that have not started.
- Only admins change statuses and manage services. The whole `/admin` router requires the admin role.
- Registration always creates a CUSTOMER. The admin account comes from the seed script.

---

## Handling concurrent bookings

A simple "check if the slot is free, then insert" has a race condition: two requests can both check before either saves, and both succeed.

To prevent it, `create_booking` loads the service with **`SELECT ... FOR UPDATE`** inside the transaction. A second request for the same service waits at that line until the first one commits, then its overlap check sees the new booking and returns **409**. Requests for different services lock different rows, so they don't wait for each other. The lock lives in PostgreSQL, so it also works with several backend instances.

Status changes and cancels lock the booking row the same way, so an admin update and a customer cancel can't overwrite each other.

`tests/test_concurrency.py` starts 8 threads at the same moment for the same slot and checks that exactly one booking is created.

---

## Testing

```bash
cd backend
venv\Scripts\activate
pytest
```

69 tests, run against a separate `<db>_test` database that is created automatically (your normal data is not touched):

| File | What it covers |
|---|---|
| `test_auth.py` | Register, login, duplicate email, weak passwords, role cannot be injected, invalid/expired token, 401 vs 403 |
| `test_services.py` | Search, filters, sorting, pagination, admin-only actions, duplicate names, partial update, soft delete |
| `test_bookings.py` | Overlaps, back-to-back, business hours, past/too far dates, price snapshot, ownership (404), cancel rules |
| `test_booking_status.py` | All 25 status changes (allowed and rejected) and the full happy path |
| `test_concurrency.py` | Simultaneous requests for the same slot → exactly one succeeds |

Frontend checks: `npm run lint` and `npm run build`.

---

## Screenshots

| | |
|---|---|
| **Services (search, filter, sort)** ![](docs/screenshots/02-services.png) | **Service details** ![](docs/screenshots/06-service-detail.png) |
| **Booking form** ![](docs/screenshots/07-booking-form.png) | **Booking created** ![](docs/screenshots/08-booking-created.png) |
| **Slot already booked (409)** ![](docs/screenshots/09-slot-already-booked.png) | **My bookings** ![](docs/screenshots/10-my-bookings.png) |
| **Customer dashboard** ![](docs/screenshots/05-customer-dashboard.png) | **Form validation** ![](docs/screenshots/04-register-validation.png) |
| **Admin dashboard** ![](docs/screenshots/11-admin-dashboard.png) | **Manage services** ![](docs/screenshots/12-admin-services.png) |
| **Bookings filtered by status** ![](docs/screenshots/14-admin-bookings-filtered.png) | **Change booking status** ![](docs/screenshots/15-admin-booking-detail.png) |
| **Users** ![](docs/screenshots/16-admin-users.png) | **Empty state** ![](docs/screenshots/03-empty-state.png) |
| **Swagger API docs** ![](docs/screenshots/17-swagger-docs.png) | **Mobile** ![](docs/screenshots/18-mobile-services.png) |

---

## Assumptions and trade-offs

- **Availability** means: a service is active, and one service can have only one booking at a time (like one technician). A real product would have providers with their own schedules.
- **Business hours and time zone** are configurable; I used 09:00–18:00 Nepal time.
- **Reopening** completed or cancelled bookings is not allowed — final states stay final.
- **Row lock vs exclusion constraint:** a PostgreSQL exclusion constraint on time ranges would also block overlaps at database level. I chose the row lock because it is easier to read and explain, and it is proven by a test.
- **Token in localStorage:** simple and survives a refresh, but readable by JavaScript if the site had an XSS bug. An httpOnly cookie with refresh tokens would be safer.
- **OFFSET pagination and `ILIKE` search** are fine for this size; for very large tables I would use keyset pagination and a trigram / full-text index.
- The user is loaded from the database on each request (not just trusted from the token), so disabled accounts and role changes apply immediately.

## What I would add next

- Refresh tokens with httpOnly cookies, and rate limiting on login
- Redis cache for the public service list (invalidated when an admin changes a service)
- Background jobs for booking emails, WebSockets for live status updates
- A status history table (who changed what and when)
- GitHub Actions CI running tests, lint and build on every push
- Frontend end-to-end tests (Playwright)
