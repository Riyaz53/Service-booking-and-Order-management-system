# Service Booking & Order Management System — Design

## 1. Assumptions & Design Decisions

The assignment leaves some rules open. These are the rules this system follows, and why.

### 1.1 Roles
- Registration always creates a **CUSTOMER**. The **ADMIN** account is created by a seed script.
- **Why:** letting users pick their role at sign-up would let anyone make themselves admin (privilege escalation).
- Only customers create bookings; admins manage services and bookings.

### 1.2 Service availability
- A service has an `is_active` flag. Inactive services are hidden from customers and cannot be booked.
- A service has a `duration_minutes`. A booking occupies `[start_time, end_time)`, where `end_time = start_time + duration`.
- **Two non-cancelled bookings for the same service may not overlap in time.**
- **Why:** realistic (one provider cannot be in two places at once) while staying simple.

### 1.3 Concurrent bookings (no double booking)
- When a booking is created, the service's row is **locked** with `SELECT ... FOR UPDATE` inside a database transaction.
- While the lock is held, any other booking request for the **same service** waits. The first request checks for overlapping bookings, saves, and commits; then the next request runs its check and sees that booking.
- If the slot is taken, the API returns **409 Conflict**.
- **Why:** a plain "check, then insert" has a race condition: two requests can both pass the check before either one saves. Locking the service row makes bookings for the same service happen one at a time. Bookings for different services do not block each other.

### 1.4 Booking time rules
- Start time must be **in the future**.
- Booking must fit within **business hours 09:00–18:00, Nepal time (Asia/Kathmandu, UTC+5:45)**. The time zone and hours are set in .env.
- Start time at most **60 days ahead**.
- All timestamps are stored in **UTC** (`timestamptz`); the frontend displays Nepal time.

### 1.5 Booking status state machine

| From          | Allowed to              |
|---------------|-------------------------|
| PENDING       | CONFIRMED, CANCELLED    |
| CONFIRMED     | IN_PROGRESS, CANCELLED  |
| IN_PROGRESS   | COMPLETED               |
| COMPLETED     | — (final)               |
| CANCELLED     | — (final)               |

- New bookings start as **PENDING**.
- Transitions are defined in **one mapping** and checked by **one function**; anything else returns **409 Invalid status transition**.
- **No reopening:** COMPLETED and CANCELLED are final by design. A customer who needs the service again creates a new booking, keeping history accurate.
- Steps cannot be skipped (e.g. PENDING → COMPLETED is rejected).

### 1.6 Cancellation and ownership
- **Customer:** may cancel only **their own** booking, only while **PENDING or CONFIRMED**, and only **before its start time**.
- **Admin:** may cancel any booking where the state machine allows it.
- A customer requesting another customer's booking gets **404 Not Found** (not 403), so the API does not reveal that the booking exists.

### 1.7 Deleting a service
- "Delete" is a **soft delete** (`is_active = false`).
- The foreign key from bookings to services uses `ON DELETE RESTRICT`, so a service with bookings can never be hard-deleted.
- **Why:** existing bookings reference the service; deleting it would break or erase booking history.

### 1.8 Price snapshot
- On booking creation, the service's current price is copied to `bookings.price_at_booking`.
- **Why:** later price changes must not alter past bookings (like a receipt).

### 1.9 Money
- Stored as `NUMERIC(10,2)` in PostgreSQL and `Decimal` in Python, never `float`.
- **Why:** floats are imprecise (`0.1 + 0.2 != 0.3`); money must be exact.

### 1.10 Authentication
- Passwords hashed with **bcrypt** (one-way, deliberately slow); plain passwords are never stored.
- Login returns a **JWT access token** valid for **30 minutes**; the backend verifies signature and expiry on every protected request.
- Refresh tokens are a planned bonus feature.

## 2. Database Schema

Three tables: `users`, `services`, `bookings`.
Every table has an `id` primary key and `created_at` / `updated_at` timestamps (UTC).

### 2.1 ER Diagram

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : "makes"
    SERVICES ||--o{ BOOKINGS : "is booked in"

    USERS {
        int id PK
        varchar full_name
        varchar email UK
        varchar hashed_password
        enum role "CUSTOMER or ADMIN"
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }

    SERVICES {
        int id PK
        varchar name UK
        text description
        numeric price "10,2 - must be >= 0"
        int duration_minutes "must be > 0"
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }

    BOOKINGS {
        int id PK
        int user_id FK
        int service_id FK
        timestamptz start_time
        timestamptz end_time "must be after start_time"
        enum status "PENDING by default"
        text notes "optional"
        numeric price_at_booking
        timestamptz created_at
        timestamptz updated_at
    }
```

### 2.2 Relationships

- **User → Bookings: one-to-many.** One user can have many bookings; each booking belongs to exactly one user.
- **Service → Bookings: one-to-many.** One service can be booked many times; each booking is for exactly one service.
- `bookings` is the table that links users and services.

### 2.3 Tables

#### users
| Column | Type | Rules | Purpose |
|---|---|---|---|
| id | INTEGER | primary key | Unique id |
| full_name | VARCHAR(100) | not null | Display name |
| email | VARCHAR(255) | not null, **unique** | Login id; no two accounts share an email |
| hashed_password | VARCHAR(255) | not null | bcrypt hash, never the real password |
| role | ENUM(CUSTOMER, ADMIN) | not null, default CUSTOMER | Controls what the user can do |
| is_active | BOOLEAN | default true | Lets an admin disable an account |
| created_at / updated_at | TIMESTAMPTZ | set automatically | When the row was created / last changed |

#### services
| Column | Type | Rules | Purpose |
|---|---|---|---|
| id | INTEGER | primary key | Unique id |
| name | VARCHAR(100) | not null, **unique** | Avoids duplicate services |
| description | TEXT | optional | Details shown to customers |
| price | NUMERIC(10,2) | not null, **>= 0** | Exact money value |
| duration_minutes | INTEGER | not null, **> 0** | Used to calculate a booking's end time |
| is_active | BOOLEAN | default true | Soft delete / hide from customers |
| created_at / updated_at | TIMESTAMPTZ | set automatically | |

#### bookings
| Column | Type | Rules | Purpose |
|---|---|---|---|
| id | INTEGER | primary key | Unique id |
| user_id | INTEGER | **FK → users.id**, ON DELETE RESTRICT | Who booked |
| service_id | INTEGER | **FK → services.id**, ON DELETE RESTRICT | What was booked |
| start_time | TIMESTAMPTZ | not null | When the service starts |
| end_time | TIMESTAMPTZ | not null, **> start_time** | start_time + service duration |
| status | ENUM(PENDING, CONFIRMED, IN_PROGRESS, COMPLETED, CANCELLED) | not null, default PENDING | Current state (see 1.5) |
| notes | TEXT | optional | Extra details from the customer |
| price_at_booking | NUMERIC(10,2) | not null, >= 0 | Price copied at booking time (see 1.8) |
| created_at / updated_at | TIMESTAMPTZ | set automatically | |

### 2.4 Indexes

| Index | Why |
|---|---|
| users.email (unique) | Fast login lookup, and enforces unique emails |
| bookings.user_id | Fast "my bookings" page |
| bookings.service_id | Fast overlap check when creating a booking |
| bookings.status | Admin filter by status |
| bookings.start_time | Admin filter by date, sorting by date |

## 3. API Design

- All endpoints start with `/api/v1` (version 1, so a future v2 would not break old clients).
- Request and response bodies are JSON.
- Protected endpoints need the header `Authorization: Bearer <access_token>`.
- Interactive docs (Swagger) are available at `/docs` when the backend is running.

### 3.1 Who can call what

| Label | Meaning |
|---|---|
| Public | No login needed |
| Logged in | Any logged-in user (customer or admin) |
| Customer | Logged-in user with role CUSTOMER |
| Owner / Admin | The customer who owns the booking, or any admin |
| Admin | Logged-in user with role ADMIN |

### 3.2 Endpoints

#### Health
| Method | URL | Who | Description | Success |
|---|---|---|---|---|
| GET | `/health` | Public | Check that the API is running | 200 |

#### Auth
| Method | URL | Who | Body | Success | Errors |
|---|---|---|---|---|---|
| POST | `/api/v1/auth/register` | Public | full_name, email, password | 201 user | 409 email already registered, 422 invalid input |
| POST | `/api/v1/auth/login` | Public | email, password | 200 access_token | 401 wrong email or password |
| GET | `/api/v1/auth/me` | Logged in | – | 200 user | 401 missing/invalid/expired token |

#### Services
| Method | URL | Who | Body / Query | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/v1/services` | Public | query: search, min_price, max_price, sort_by, order, page, size | 200 paginated list (active only) | 422 bad query values |
| GET | `/api/v1/services/{id}` | Public | – | 200 service | 404 not found or inactive |
| POST | `/api/v1/services` | Admin | name, description, price, duration_minutes | 201 service | 409 name already exists |
| PATCH | `/api/v1/services/{id}` | Admin | any of: name, description, price, duration_minutes, is_active | 200 service | 404, 409 |
| DELETE | `/api/v1/services/{id}` | Admin | – | 204 (soft delete: sets is_active = false) | 404 |

#### Bookings (customer side)
| Method | URL | Who | Body / Query | Success | Errors |
|---|---|---|---|---|---|
| POST | `/api/v1/bookings` | Customer | service_id, start_time, notes | 201 booking (status PENDING) | 400 breaks a time rule, 404 service not found/inactive, 409 slot already booked |
| GET | `/api/v1/bookings/me` | Customer | query: status, page, size | 200 paginated list of own bookings | – |
| GET | `/api/v1/bookings/{id}` | Owner / Admin | – | 200 booking | 404 not found or not yours |
| POST | `/api/v1/bookings/{id}/cancel` | Owner | – | 200 booking (status CANCELLED) | 404 not found or not yours, 409 cannot be cancelled |

#### Admin
| Method | URL | Who | Body / Query | Success | Errors |
|---|---|---|---|---|---|
| GET | `/api/v1/admin/bookings` | Admin | query: status, service_id, date_from, date_to, sort_by, order, page, size | 200 paginated list of all bookings | 422 bad query values |
| PATCH | `/api/v1/admin/bookings/{id}/status` | Admin | status | 200 booking | 404, 409 invalid status transition |
| GET | `/api/v1/admin/services` | Admin | query: search, is_active, page, size | 200 paginated list (active and inactive) | – |
| GET | `/api/v1/admin/users` | Admin | query: role, search, page, size | 200 paginated list of users | – |
| GET | `/api/v1/admin/stats` | Admin | – | 200 counts for the admin dashboard | – |

Every endpoint marked Logged in, Customer, Owner or Admin also returns **401** without a valid token, and endpoints for a specific role return **403** when called by the wrong role.

### 3.3 HTTP status codes

| Code | Name | When we use it |
|---|---|---|
| 200 | OK | Successful read or update |
| 201 | Created | Something new was created (user, service, booking) |
| 204 | No Content | Successful delete, nothing to return |
| 400 | Bad Request | Input is well-formed but breaks a business rule (e.g. booking in the past) |
| 401 | Unauthorized | Not logged in, or token invalid/expired ("who are you?") |
| 403 | Forbidden | Logged in, but the role is not allowed ("I know you, but no") |
| 404 | Not Found | Item does not exist, or belongs to someone else (see 1.6) |
| 409 | Conflict | Clashes with current data: duplicate email, slot taken, invalid status change |
| 422 | Unprocessable Entity | Input has the wrong format (missing field, bad email); returned by Pydantic |
| 500 | Internal Server Error | Unexpected bug; logged on the server, generic message to the client |

### 3.4 Error response format

Every error has the same shape, so the frontend can always read `detail`:

```json
{ "detail": "This time slot is already booked" }
```

For 422 validation errors, FastAPI returns `detail` as a list of field errors.

### 3.5 Pagination, filtering and sorting

Every list endpoint returns the same shape:

```json
{
  "items": [ ... ],
  "total": 42,
  "page": 1,
  "size": 10,
  "pages": 5
}
```

- `page` starts at 1. `size` defaults to 10, maximum 100.
- `sort_by` accepts only known columns (services: `name`, `price`, `created_at`; bookings: `start_time`, `created_at`). `order` is `asc` or `desc`.
- Unknown sort values are rejected with 422, so users cannot sort by arbitrary columns.

### 3.6 Example bodies

Create booking request:
```json
{
  "service_id": 3,
  "start_time": "2026-12-10T10:00:00Z",
  "notes": "Please call before arriving"
}
```

Booking response:
```json
{
  "id": 15,
  "status": "PENDING",
  "start_time": "2026-12-10T10:00:00Z",
  "end_time": "2026-12-10T11:00:00Z",
  "notes": "Please call before arriving",
  "price_at_booking": "499.00",
  "service": { "id": 3, "name": "AC Repair" },
  "user": { "id": 7, "full_name": "Test Customer", "email": "customer@example.com" },
  "created_at": "2026-12-03T09:15:00Z",
  "updated_at": "2026-12-03T09:15:00Z"
}
```

Update booking status request (admin):
```json
{ "status": "CONFIRMED" }
```

## 4. Project Structure

```
service-booking/
├── backend/                     FastAPI application
│   ├── app/
│   │   ├── main.py              Creates the app, adds routers, error handlers, CORS
│   │   ├── dependencies.py      Shared helpers for routes: get_current_user, require_admin
│   │   ├── core/
│   │   │   ├── config.py        Reads settings from environment variables (.env)
│   │   │   ├── database.py      Database engine, session and get_db
│   │   │   ├── security.py      Password hashing (bcrypt) and JWT create/verify
│   │   │   ├── logging_config.py  Logging setup
│   │   │   └── exceptions.py    Our custom errors (NotFound, Conflict, ...) and their handlers
│   │   ├── models/              SQLAlchemy models = database tables
│   │   │   ├── user.py
│   │   │   ├── service.py
│   │   │   └── booking.py
│   │   ├── schemas/             Pydantic schemas = shape of request and response data
│   │   │   ├── common.py        Pagination response
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── service.py
│   │   │   └── booking.py
│   │   ├── routers/             HTTP endpoints only: read request, call a service function, return response
│   │   │   ├── auth.py
│   │   │   ├── services.py
│   │   │   ├── bookings.py
│   │   │   └── admin.py
│   │   └── services/            Business logic: rules, checks, database queries
│   │       ├── auth_service.py
│   │       ├── catalog_service.py   Logic for the services table ("catalog" avoids the name service_service)
│   │       ├── booking_service.py   Booking rules, row lock, status transitions
│   │       └── user_service.py
│   ├── alembic/                 Database migrations (versioned changes to the schema)
│   ├── alembic.ini
│   ├── tests/                   Pytest tests
│   ├── scripts/seed.py          Creates the admin, a demo customer and sample services
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                    Next.js application (TypeScript + Tailwind)
│   ├── src/
│   │   ├── app/                 One folder per page (Next.js App Router)
│   │   ├── components/          Reusable UI pieces
│   │   ├── lib/
│   │   │   ├── api.ts           One place for all backend calls (adds token, reads errors)
│   │   │   ├── auth-context.tsx Keeps the logged-in user and token, login/logout functions
│   │   │   └── format.ts        Date and money formatting
│   │   └── types/index.ts       TypeScript types matching the API responses
│   ├── package.json
│   └── Dockerfile
├── docs/                        Design document, screenshots
├── docker-compose.yml           Runs database + backend + frontend together
├── .env.example                 List of required environment variables (no real secrets)
└── README.md
```

### 4.1 How a request flows through the backend

```
HTTP request
   → router         (checks login/role via dependencies, validates input with a Pydantic schema)
   → service        (applies business rules, reads/writes the database)
   → model          (SQLAlchemy talks to PostgreSQL)
   ← service returns the result, or raises a custom error (e.g. ConflictError)
   ← router returns the response; custom errors are turned into JSON by one central handler
```

- **Routers** do not contain business rules.
- **Services** do not know about HTTP; they raise our own errors and the central handler picks the status code.
- This keeps each file small with one job, and makes services easy to test.

## 5. Frontend Pages

| Page | URL | Who | APIs used |
|---|---|---|---|
| Login | `/login` | Public | POST /auth/login, GET /auth/me |
| Register | `/register` | Public | POST /auth/register |
| Customer Dashboard | `/dashboard` | Customer | GET /auth/me, GET /bookings/me |
| Service Listing | `/services` | Public | GET /services (search, price filter, sort, pages) |
| Service Details | `/services/[id]` | Public | GET /services/{id} |
| Booking Creation | `/services/[id]/book` | Customer | GET /services/{id}, POST /bookings |
| My Bookings | `/bookings` | Customer | GET /bookings/me, POST /bookings/{id}/cancel |
| Booking Details | `/bookings/[id]` | Owner / Admin | GET /bookings/{id} (admin also: PATCH status) |
| Admin Dashboard | `/admin` | Admin | GET /admin/stats |
| Admin Service Management | `/admin/services` | Admin | GET /admin/services, POST/PATCH/DELETE /services |
| Admin Booking Management | `/admin/bookings` | Admin | GET /admin/bookings, PATCH /admin/bookings/{id}/status |
| Admin Users | `/admin/users` | Admin | GET /admin/users |

### 5.1 Route protection
- After login the token and user are kept in a React context (and the token in `localStorage` so a page refresh keeps you logged in).
- A `ProtectedRoute` component wraps restricted pages: not logged in → redirect to `/login`; wrong role → redirect to that role's home page.
- If any API call returns 401 (expired token), the user is logged out and sent to `/login`.
- The frontend check is only for user experience. **Real protection is in the backend**, which checks the token and role on every request.

### 5.2 Reusable components
| Component | Used for |
|---|---|
| Navbar | Links change by role (customer / admin / logged out) |
| ProtectedRoute | Role-based page protection |
| Button, Input, Select, Textarea | Consistent form controls with error text |
| Spinner | Loading state |
| ErrorMessage | Shows API error `detail` |
| EmptyState | "No bookings yet" style messages |
| Pagination | Previous / next and page number for every list |
| StatusBadge | Coloured label for booking status |
| ServiceCard | One service in the listing |
| ServiceForm | Create and edit service (admin) |

### 5.3 Every data page handles three states
1. **Loading**: spinner while waiting for the API.
2. **Error**: message from the API with a retry option.
3. **Empty**: friendly message when the list has no items.
