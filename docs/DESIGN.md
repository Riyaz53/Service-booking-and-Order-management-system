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
- The overlap rule is enforced **by PostgreSQL** with an **exclusion constraint** on `(service_id, time range)` for non-cancelled bookings.
- If two requests race for the same slot, the database accepts one and rejects the other; the API returns **409 Conflict**.
- **Why:** a "check, then insert" in application code has a race condition. The database is the single source of truth, so the rule holds even with several backend instances.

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
