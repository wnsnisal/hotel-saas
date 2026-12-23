# Phase 1 — Business Requirements (Decision Record)

Status: **Draft — awaiting approval**
Last updated: 2026-12-19

## 1. Product

A multi-tenant, cloud-hosted Hotel Management and POS SaaS for small and growing
hotels and guest houses in Sri Lanka (including entrepreneurs returning from overseas).
Future verticals: restaurants, supermarkets, grocery, hardware.

Two worlds:

| Platform (our company) | Tenant workspace (each hotel) |
|---|---|
| Tenants, plans, billing, module access, support | Rooms, bookings, POS, stock, staff, reports |
| Sees all tenants (summary level) | Sees only its own data — strictly isolated |

## 2. Decisions

| # | Topic | Decision | Design / architecture impact |
|---|---|---|---|
| D1 | Properties per tenant | Data model supports **multiple properties**; MVP UI shows **one** property | Every hotel record carries `property_id`; property switcher hidden in MVP |
| D2 | Version 1 scope | **All modules**: Hotel (front desk + housekeeping), Restaurant POS, Inventory, Purchases & Suppliers, Expenses, Employees, Reports, Settings | Large scope → we still design/build in a defined order (see §5) |
| D3 | Taxes & charges | **Configurable per tenant** (e.g. VAT, 10% service charge, SSCL) | Tax settings screen; tax rules applied to room + POS bills |
| D4 | Currency | **Dual currency**: base LKR + foreign (e.g. USD) with exchange rate | Rates screen; bills show both; payments may be in either |
| D5 | Online channels | **Manual entry only** in v1; OTA/channel manager & booking engine later | Booking source field (Walk-in, Phone, Booking.com…) kept for reporting |
| D6 | Restaurant customers | Serves **hotel guests and outside walk-in customers** | POS works independently of hotel; "Charge to room" only for in-house guests |
| D7 | Kitchen orders | **Printed KOTs** (no kitchen display screen) | Need a printing strategy from a browser app (see Risks) |
| D8 | Connectivity | **Online only** — fully server-hosted, no offline mode | Simpler architecture; hotels need reliable internet (4G backup advised) |
| D9 | Language | **English only** | Still keep UI text out of code where practical, to allow future translation |
| D10 | Pricing model | **Yearly plans**; core modules included, complex modules are paid add-ons; custom features billed separately; **free trial with all features** | Module entitlement system per tenant; trial expiry flow; Super Admin manages plans/add-ons |

## 3. User types

### Platform
- **Super Admin** — tenants, plans, add-ons, module access, trials, suspensions, platform reports.
- **Platform Support** (later) — limited, audited view into a tenant to help them.

### Tenant (default roles — each tenant can edit or create roles)
- **Owner** — subscription, business setup, users & roles, all reports.
- **Manager** — daily operations, approvals (discounts, voids, expenses), reports.
- **Front Desk** — reservations, check-in/out, guest folio, payments.
- **Housekeeping** — room status updates, maintenance issues.
- **Cashier** — POS orders & payments, shift open/close.
- **Waiter / Steward** — table orders, send KOT, charge to room.
- **Kitchen** — receives printed KOTs (may not need a login in v1).
- **Store Keeper** — stock, GRN, stock counts, wastage.
- **Accountant** — expenses, supplier payments, financial reports.

### External (no login in v1)
- **Guest**, **Walk-in customer**, **Supplier**.

## 4. Workflows to diagram

| ID | Flow | Penpot page |
|---|---|---|
| P1 | Tenant onboarding (sign-up → trial → setup wizard → invite staff) | 02 |
| P2 | Subscription lifecycle (trial → yearly plan → renew → overdue → suspend → reactivate) | 02 |
| P3 | Module & add-on management | 02 |
| H1 | Reservation | 03 |
| H2 | Check-in (reservation + walk-in) | 03 |
| H3 | Stay & folio (room + POS charges) | 03 |
| H4 | Check-out & payment | 03 |
| H5 | Housekeeping cycle | 03 |
| R1 | Restaurant order (dine-in / takeaway / room service, guest or walk-in) | 04 |
| R2 | Cashier shift open/close | 04 |
| B1 | Purchasing (PO → GRN → supplier bill → payment) | 05 |
| B2 | Expenses | 05 |
| B3 | Employees, users & roles | 05 |
| B4 | Reports | 05 |

## 5. Proposed build order (all in v1, but sequenced)

1. Platform core: tenants, auth, users/roles, settings (taxes, currency), module entitlements
2. Hotel: rooms, reservations, check-in/out, folio, housekeeping
3. Restaurant POS + KOT printing + charge-to-room
4. Inventory + Purchases & Suppliers
5. Expenses + Employees
6. Reports
7. Super Admin billing (plans, add-ons, trial expiry)

## 5a. Stage 1 scope (revised 2026-12-20 — replaces D2 and §5 for the first release)

The first release is cut down to independent modules. Optional modules are switched
ON / OFF per tenant by our team in the Super Admin dashboard (no self-service in Stage 1).

| Module | Type | Contents |
|---|---|---|
| Store (Inventory) | Default | GRN (stock in), issue / transfer to kitchen & bar, adjustments, counts, low-stock alerts |
| Restaurant Orders (POS) | Default | Tables, orders, printed KOTs, bills, payments (LKR / USD), cashier shifts, recipe stock deduction |
| Reports | Default | Reports from enabled modules only + daily owner email |
| Bar Management | Optional | Bar outlet, tabs, pour sizes (ml), nightly bottle count & variance |
| Hotel Reservations | Optional | Rooms, reservations, check-in / out, folio, charge-to-room |

Platform core (always on): tenants, users & roles, permissions, settings, audit log, Super Admin.
Switching a module OFF hides menus and blocks its API (403); data is never deleted.
Tenancy (D11, 2026-12-20): every hotel is a tenant on the shared platform (one app, one database, `tenant_id`),
not a separate deployment. Each hotel gets its own subdomain (`abc.yourapp.lk`, stored in `tenants.slug`) via wildcard
DNS; Super Admin uses `admin.yourapp.lk`. Differences between hotels live in `tenant_modules` and `tenant_settings`
(logo, currency, taxes, receipt text), never in hotel-specific code. Custom domains may be added later.
Deferred: purchase orders & supplier payables (B1), expenses (B2), employees/HR (B3 beyond users), online plans & billing.
Blueprint (module map, architecture, ER diagram, flows F0–F5): Penpot page "10 · Stage 1 Blueprint".

## 6. Risks & open questions

- **KOT printing from a web app** — browser print dialogs are slow for kitchens. Options: browser
  print to a default thermal printer, or a small local "print agent" later. Decide in Phase 6.
- **Internet dependency** — no offline mode; outage = no POS. Mitigation: advise 4G backup router.
- **Scope** — all modules in v1 is a lot for one developer; consider a "pilot" release to 1–2 friendly hotels after step 3.
- **Open:** Which modules are free vs paid add-ons? Trial length (14 / 30 days)? Plan names & prices?
