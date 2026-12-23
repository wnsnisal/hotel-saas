# Backend architecture (Phase 6)

Status: approved 2026-12-23 · Stack: FastAPI · SQLAlchemy 2.0 (sync, psycopg 3) · Alembic · Pydantic · PostgreSQL

## Decisions

| # | Decision |
|---|---|
| B1 | Database access is SQLAlchemy 2.0 in **sync** mode with psycopg 3; migrations with Alembic. |
| B2 | Build order: foundation M0–M3 first, then each module's backend followed by its frontend. |
| B3 | Tooling: uv (packages + Python version), ruff (lint/format), mypy, pytest against a real PostgreSQL, Docker Compose for local PostgreSQL and Mailpit. |
| B4 | One Git repository: `docs/`, `backend/`, `frontend/`. |

## Repository layout

```
hotel-saas/
  docs/
  backend/
  frontend/             (later)
  docker-compose.yml    PostgreSQL + Mailpit for local development
```

## Backend layout

```
backend/
  app/
    main.py             creates the app, middleware, mounts module routers
    core/               shared building blocks, no business rules
      config.py         settings from .env (pydantic-settings)
      db.py             engine, session, Base model (id, tenant_id, timestamps)
      security.py       password and PIN hashing (Argon2), JWT
      tenancy.py        Host subdomain → tenant
      permissions.py    permission checks, e.g. require("bar.receive_tabs")
      modules.py        module guard (is this module ON for the tenant?)
      money.py          Decimal helpers, rounding, tax maths (SC, then VAT)
      business_day.py   04:00 cut-off, Asia/Colombo
      errors.py         one error format for the whole API
      audit.py          audit log for voids, discounts, PIN approvals, setup changes
    modules/
      platform/         tenants, modules ON/OFF, operating setup versions (Super Admin)
      core/             users, roles, permissions, settings, outlets, taxes
      store/            items, locations, stock ledger, GRN, issue, count
      pos/              menu, recipes, tables, orders, KOT, bills, payments, shifts
      bar/              tabs, pour sizes, bottle count
      hotel/            rooms, reservations, folios, check-in/out, night audit
      reports/          read-only queries, owner email
    worker/             scheduled jobs
  alembic/
  tests/
```

Each module has the same five files:

| File | Job |
|---|---|
| `models.py` | SQLAlchemy tables |
| `schemas.py` | Pydantic request and response shapes |
| `repository.py` | Database queries; always filtered by `tenant_id` |
| `service.py` | Business rules |
| `router.py` | HTTP endpoints under `/api/v1/<module>/…` |

**Rule between modules:** a module calls another module's service, never its tables. Example: charge-to-room is `pos.service` → `hotel.service.post_charge()`, which checks that Hotel is ON.

## Request pipeline

Every request passes the same FastAPI dependencies, attached at router level so nobody can forget them:

1. **Auth:** valid access token → user (401 if not).
2. **Tenant:** `Host` subdomain → tenant, and it must match the token's tenant (403).
3. **Module guard:** the module is ON for this tenant (403).
4. **Permission:** the user's role allows the action (403).
5. **Module code:** router → service → repository.

## Security

- **Same origin:** the API is served at `<hotel>.yourapp.lk/api` behind a reverse proxy, so there are no cross-site requests and cookies stay on that subdomain.
- **Tokens:** access token (15 min) plus refresh token, both in httpOnly, Secure, SameSite=Lax cookies. Refresh tokens are stored hashed and rotated, and they can be revoked.
- **CSRF:** unsafe methods (POST/PUT/PATCH/DELETE) must send a custom header that the frontend adds.
- **PIN switch** on shared POS devices: a PIN works only on a device with a valid session for that hotel. After 5 wrong tries it locks, and every switch is audited.
- **Hashing and rate limits:** Argon2 for passwords and PINs. Login and PIN are rate-limited.
- **Tenant isolation:** `tenant_id` is added in the repository base class. A dedicated test suite proves one hotel can never read another's data. PostgreSQL Row-Level Security is a later second lock.
- **Secrets:** secrets live only in `.env`, which is never committed.

## Data rules

- **Money:** `NUMERIC(12,2)` and `Decimal`, never float. All tax maths lives in `money.py`.
- **Time:** timestamps are stored in UTC. `business_date` uses the 04:00 cut-off in Asia/Colombo.
- **IDs:** UUID primary keys. Human numbers (R-1042, GRN-0312, F-0212) come from a per-tenant counter table.
- **Frozen history:** bills copy their taxes, payments keep their exchange rate, and stock changes only through ledger rows.

## Worker

A separate process with APScheduler runs:
- the night audit per tenant after the cut-off;
- the owner summary email;
- low-stock alerts.

A `job_runs` table makes each job idempotent, so a repeated run never posts twice. Stage 1 has no Redis or Celery.

## Milestones

| # | Milestone | Learning focus |
|---|---|---|
| M0 | Skeleton: Docker PostgreSQL, FastAPI health check, settings, Alembic, pytest, ruff | Project setup |
| M1 | Tenants, modules, tenant from subdomain, Super Admin account | Multi-tenancy |
| M2 | Users, roles, permissions, login/refresh, PIN switch, full pipeline, isolation tests | Auth and security |
| M3 | Settings, taxes, outlets, versioned operating setup, business day | Configuration and versioning |
| M4 | Store: items, locations, ledger, GRN, issue, count with approval | Ledgers and transactions |
| M5 | Restaurant POS: menu, recipes, orders, KOT, bills, payments, shifts | Core business |
| M6 | Bar: tabs, pour sizes, main-cashier mode, bottle count | Reuse of POS |
| M7 | Hotel: rooms, reservations, folio, check-in/out, night audit | Worker jobs |
| M8 | Reports and owner email | Read-only queries |

After M3 the frontend foundation is built (see the frontend architecture, to come). From M4 on, each module's backend is followed by its frontend screens.
