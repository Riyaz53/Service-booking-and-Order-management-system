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
- Booking must fit within **business hours 09:00–18:00**.
- Start time at most **60 days ahead**.
- All timestamps are stored in **UTC** (`timestamptz`); the frontend displays local time.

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
