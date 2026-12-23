# Stage 1 — Blueprint (Modules · Architecture · Data Model · Flows)

Status: **Draft: awaiting approval**
Last updated: 2026-12-20
Design source of truth: Penpot page **"10 · Stage 1 Blueprint"** (sections S0, S1, S2, F0–F5).
Related: [01-business-requirements.md](01-business-requirements.md) §5a (scope) and D11 (tenancy).

---

## 1. Goal of Stage 1

Ship a small, sellable first release for Sri Lankan hotels, guest houses and restaurants.
It is built from **independent modules**. Every customer gets the default modules. Our team
switches the optional modules on or off for each customer.

## 2. Modules

| Module | Type | What it does |
|---|---|---|
| **Store** (Inventory) | Default | GRN (stock in), issue / transfer to kitchen & bar, adjustments, counts, low-stock alerts |
| **Restaurant Orders** (POS) | Default | Tables, orders, printed KOTs, bills, payments (LKR / USD), cashier shifts, recipe stock deduction |
| **Reports** | Default | Reports from enabled modules only + nightly owner email |
| **Bar Management** | Optional | Bar outlet, tabs, pour sizes (ml), nightly bottle count & variance |
| **Hotel Reservations** | Optional | Rooms, reservations, check-in / out, folio, charge-to-room, housekeeping status |

**Platform core (always on):** tenants, users, roles and permissions, tenant settings (currency, taxes, branding), audit log, Super Admin.

### Module ON / OFF rules
- Only **our Super Admins** can switch modules (in the Super Admin app). Tenants cannot.
- **OFF** means the menus are hidden in the UI **and** the backend returns `403` for that module's API.
- **Data is never deleted** when a module is switched off. Switching it back on brings everything back.
- Optional modules are billed **manually** in Stage 1. Online plans and payments come later.

### Deferred (not in Stage 1)
Purchase orders & supplier payables, expenses, employees / HR / payroll (beyond user accounts),
online plans & billing, OTA / channel manager, kitchen display screens, offline mode.

---

## 3. Tenancy: each hotel feels like its own system

Every hotel is a **tenant** on one shared platform. Hotels do **not** get separate deployments.

| Item | How it works |
|---|---|
| Address | Each hotel gets its own subdomain: `abc.yourapp.lk`, `def.yourapp.lk`. Super Admin uses `admin.yourapp.lk`. |
| Routing | One wildcard DNS record `*.yourapp.lk` + one wildcard TLS certificate → the same Tenant app. |
| Identity | The subdomain is stored in `tenants.slug` (unique). |
| Data isolation | One database, shared schema. Every tenant table has `tenant_id`, and every query filters by it. |
| Differences between hotels | `tenant_modules` (which modules are ON) + `tenant_settings` (logo, colours, currency, taxes, receipt text). |
| New hotel | Super Admin creates the tenant, picks a subdomain and switches modules on. No new server, no new deploy. |
| Later | Custom domains (`pos.hotelghi.lk`); PostgreSQL Row-Level Security as a second lock. |

**Rule:** never write hotel-specific code (`if tenant == ABC`). A special request becomes either a
**setting** that every tenant can use or a **module** that can be switched on.

### Example tenants (used throughout the designs)

| Hotel | Subdomain | tenant_id | Store | Restaurant | Reports | Bar | Hotel |
|---|---|---|---|---|---|---|---|
| ABC: city restaurant | `abc.yourapp.lk` | 1 | ✅ | ✅ | ✅ | ❌ | ❌ |
| DEF: beach hotel, 24 rooms | `def.yourapp.lk` | 2 | ✅ | ✅ | ✅ | ✅ | ✅ |
| GHI: guest house, 8 rooms | `ghi.yourapp.lk` | 3 | ✅ | ✅ | ✅ | ❌ | ✅ |

---

## 4. High-level architecture

```mermaid
flowchart LR
  subgraph Users
    SA[Super Admin<br/>admin.yourapp.lk]
    ST[Hotel staff<br/>abc / def / ghi .yourapp.lk]
    PR[Thermal printers]
  end
  subgraph Frontend["Next.js · TypeScript · Tailwind · shadcn/ui"]
    SAA[Super Admin app]
    TA[Tenant app<br/>one deployment, all subdomains]
  end
  subgraph Backend["FastAPI modular monolith"]
    PIPE[Auth → Tenant → Module guard → Permission → Module code]
    MODS[platform · core · store · restaurant · bar · hotel · reports]
    WK[Worker: nightly jobs]
  end
  DB[(PostgreSQL<br/>shared schema + tenant_id)]
  EM[Email service]

  SA --> SAA --> PIPE
  ST --> TA --> PIPE
  TA --> PR
  PIPE --> MODS --> DB
  WK --> DB
  WK --> EM
```

| Layer | Technology | Notes |
|---|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui | Two apps: **Super Admin** and **Tenant**. The Tenant app reads the subdomain, loads branding + enabled modules, and builds menus from enabled modules + user permissions. |
| Backend | FastAPI, Pydantic, SQLAlchemy 2.0, Alembic | One app ("modular monolith"), one folder per module: `app/modules/{platform, core, store, restaurant, bar, hotel, reports}`. |
| Inside a module | router → schemas → service → repository | Router = HTTP endpoints · Schemas = Pydantic validation · Service = business rules · Repository = database access (adds `tenant_id` automatically). |
| Database | PostgreSQL | One database, shared schema, `tenant_id` on every tenant row, Alembic migrations, daily backups. |
| Worker | Scheduled jobs | Nightly owner summary email, nightly room charge (Hotel), low-stock alerts. |
| Other services | Email (SMTP / API) | Staff invites, owner summary, password reset. File storage comes later. |

### Request pipeline (every API request)

| Step | Question | Fails with |
|---|---|---|
| ① Auth | Is the JWT valid? Which user? | 401 |
| ② Tenant | Subdomain → `tenant_id`. Does it match the JWT's tenant? | 403 |
| ③ Module guard | Is this module ON for this tenant? | 403 |
| ④ Permission | Does the user's role allow this action? | 403 |
| ⑤ Module code | Router → Service → Repository | 4xx / 2xx |

**Security principle:** the frontend hides things for convenience, and the backend enforces them.
Never trust the frontend alone, because anyone can call an API directly.

### Example: a Hotel ABC user opens `abc.yourapp.lk/bar`
1. Request: `GET /api/bar/tabs` with an ABC user's JWT.
2. Tenant: `abc` → tenant 1, and the JWT also says tenant 1 ✓
3. Module guard: Bar is **OFF** for tenant 1 → **403 Forbidden**. No Bar code runs.
4. The same request from `def.yourapp.lk` → tenant 2, Bar ON → **200 OK** with DEF's data only.

---

## 5. Data model (49 tables · v1.2)

v1.1 applies changes E1–E15 found while wireframing (see §7b). New fields are marked *(v1.1)* in the Penpot ER diagram (green rows).

Conventions:
- Primary keys are `uuid`, except lookup tables keyed by `code`.
- Every tenant table has `tenant_id → tenants` (not repeated in the lists below).
- `*_by`, `cashier_id` and `waiter_id` columns all point to `users`.
- Money is `numeric`, never float. Timestamps are `timestamptz`.
- **Never delete business history:** reverse it (folio correction lines, ADJUST movements, VOID status) or deactivate it (`is_active`).

### 5.1 Platform (our company)
| Table | Key columns |
|---|---|
| `tenants` | id, name, **slug** (unique = subdomain), status (trial / active / suspended), created_at |
| `modules` | **code**, name, is_default |
| `tenant_modules` | **tenant_id + module_code**, enabled, changed_by, changed_at |
| `platform_admins` | id, email (unique), password_hash, full_name, is_active |
| `tenant_operating_settings` *(v1.2)* | id, tenant_id, version_no, **status** (SCHEDULED / ACTIVE / REPLACED / CANCELLED), **apply_mode** (NOW / NIGHT_AUDIT), applied_at, set_by → platform_admins, set_at, reason, open_shifts_at_save (jsonb snapshot for the audit), and the option values listed in §5.8. **Versioned:** each change is a new row; exactly one row is ACTIVE. Only Super Admin can write it (W14). |

### 5.2 Core (every tenant)
| Table | Key columns |
|---|---|
| `users` | id, tenant_id, email, password_hash, full_name, last_login_at, **status (INVITED / ACTIVE / INACTIVE)**, pin_hash, invite_token_hash?, invite_expires_at? |
| `roles` | id, tenant_id, name, is_system |
| `user_roles` | **user_id + role_id** (a user can hold several roles) |
| `permissions` | **code**, module_code → modules, description |
| `role_permissions` | **role_id + permission_code** |
| `properties` | id, tenant_id, name, address, phone. The model supports many; the Stage 1 UI shows one. |
| `tenant_settings` | **tenant_id**, base_currency (LKR), foreign_currency (USD), display_name, legal_name, logo_url, vat_no, email, ~~prices_include_tax~~ (moved to `tenant_operating_settings` in v1.2), business_day_ends_at (e.g. 04:00), night_audit_at (defaults to the cut-off), receipt_footer, paper_width (58MM / 80MM), adjustment_approval_limit, cash_difference_tolerance. Address and phone come from `properties`. |
| `exchange_rates` | id, currency, rate, set_by, set_at. A new row per change, so the history is kept. |
| `taxes` | id, tenant_id, name, type (TAX / CHARGE, service charge is a CHARGE), rate_pct, applies_to (RESTAURANT / BAR / ROOMS), calculated_on (SUBTOTAL / SUBTOTAL_PLUS_CHARGES), sort_order, show_on_bill (false = absorbed by the hotel), is_active |
| `audit_logs` | id, tenant_id, user_id, action, entity, entity_id, details (jsonb), created_at |

### 5.3 Store (Inventory)
| Table | Key columns |
|---|---|
| `units` | id, name (kg, l, bottle), symbol |
| `item_categories` | id, name |
| `items` | id, category_id, base_unit_id, name, sku, reorder_level, avg_cost, is_active, count_nightly, bottle_size_ml? |
| `stock_locations` | id, property_id, name, type (STORE / KITCHEN / BAR) |
| `suppliers` | id, name, phone, email |
| `stock_documents` | id, doc_no, type (GRN / ISSUE / TRANSFER / ADJUST / COUNT), from_location_id, to_location_id, supplier_id, status (DRAFT / POSTED), reason, created_by, approved_by, created_at, doc_date, supplier_ref, received_by, remarks, blind_count |
| `stock_document_lines` | id, document_id, item_id, qty, unit_cost, expected_qty, counted_qty, open_ml (open bottle), reason (WASTAGE / SPILLED / SPOILED / DAMAGED / OVER_POUR / STAFF_MEAL / COUNT_ERROR / SUSPECTED_LOSS / OTHER), note |
| `stock_movements` | id, item_id, location_id, document_id (null for sales), qty (+ in / − out), unit_cost, source (GRN / ISSUE / SALE / ADJUST), created_by, created_at |
| `stock_levels` | **item_id + location_id**, qty, updated_at |

**Stock ledger rule:** `stock_movements` is the source of truth. Every IN and OUT is a new row and
is never edited. `stock_levels` is a fast running total that the service keeps in step.

### 5.4 Restaurant & Bar POS
| Table | Key columns |
|---|---|
| `outlets` | id, property_id, name, type (RESTAURANT / BAR), ~~stock_location_id~~ (v1.2: stock now follows the prep station), **billing_outlet_id?** → outlets (empty = own cashier; set = this outlet's bills are paid at that outlet's cashier), **service_mode** (TABLE / QUICK), **room_charge_allowed** |
| `prep_stations` *(v1.2)* | id, property_id, name (Kitchen, Bar, Juice bar…), printer_name, print_enabled, **stock_location_id → Store**. Where a ticket prints **and** which stock location the recipe is deducted from. |
| `dining_tables` | id, outlet_id, name (shown as "Table 4"), seats, area |
| `menu_categories` | id, outlet_id, name, sort_order |
| `menu_items` | id, name, base_price, **prep_station_id** (replaces `print_station`), is_active, is_sold_out. No longer tied to one outlet (v1.2). |
| `menu_item_outlets` *(v1.2)* | **menu_item_id + outlet_id**, category_id → menu_categories, price_override?, is_active. One dish can be sold in several outlets with one recipe. |
| `recipes` | **menu_item_id + item_id → Store**, qty (e.g. 150 g, 30 ml) |
| `shifts` | id, outlet_id, cashier_id, opening_float, opened_at, closed_at, expected_cash, counted_cash, status (OPEN / CLOSED), approved_by, opening_float_usd, counted_cash_usd, difference_reason |
| `shift_cash_counts` | id, shift_id, currency, denomination, qty |
| `bills` *(v1.2)* | id, bill_no, **billing_outlet_id** → outlets (whose cashier takes the money), table_id?, **stay_id? → Hotel**, status (OPEN / PRINTED / PAID / VOID), subtotal, tax_total, discount_total, rounding, grand_total, printed_at?, paid_at?, shift_id?, discount_reason?, discount_approved_by? One bill holds **one or more orders**, from one or several outlets. |
| `orders` | id, outlet_id, order_no, type (DINE_IN / TAKEAWAY / TAB / ROOM), **bill_id → bills**, table_id?, shift_id, **stay_id? → Hotel**, waiter_id, tab_name? (Bar), status (OPEN / BILLED / PAID / VOID), subtotal, tax_total, grand_total (this outlet's section of the bill), opened_at, closed_at, guests. ~~bill_printed_at, discount_total, discount_reason, discount_approved_by~~ moved to `bills` in v1.2. |
| `order_taxes` | id, order_id, tax_id?, name, type, rate_pct, base_amount, amount, show_on_bill. **Copied when the bill is made**, so old bills never change. Taxes stay per order because they can differ by outlet. |
| `order_items` | id, order_id, menu_item_id, kot_id?, qty, unit_price, **list_price**, **price_reason?** (INCLUDED_IN_PLAN / COMPLIMENTARY / DRIVER_MEAL / STAFF_MEAL), **price_approved_by?**, notes, status (NEW / SENT / VOID), void_reason, voided_by |
| `kots` | id, order_id, kot_no, **prep_station_id** (replaces `station`), printed_at |
| `payments` | id, **bill_id?** (replaces `order_id`), **folio_id? → Hotel**, shift_id?, method (CASH / CARD / TRANSFER), currency, amount, exchange_rate, amount_base (LKR), received_by, created_at, reference (approval code / transfer ref), change_given |

**Billing modes (v1.2):** in **own cashier** mode (`billing_outlet_id` empty), each order gets its own bill and the outlet takes payment in its own shift. In **main cashier** mode, the outlet's orders join a bill whose `billing_outlet_id` is the main cashier's outlet:
- A bar tab linked to a table or room is added to that table's or room's open bill automatically.
- A tab with only a name waits in the main cashier's "Unbilled tabs" list.
- The bartender cannot take payment.

**Stock rule (v1.2):** a sale deducts each recipe line from the stock location of the item's **prep station**, not of the outlet. So fried rice sold at the bar comes out of Kitchen stock, while the revenue still belongs to the Bar outlet.

**Bar adds no new tables.** Bar uses `outlets.type = BAR`, `orders.type = TAB` (with `tab_name`; `opened_at` drives the long-open tab warning),
recipes in ml (a 30 ml shot uses 30 ml of a 750 ml bottle), and `stock_documents.type = COUNT`
for the nightly bottle count (items with `count_nightly`; lines hold `counted_qty` + `open_ml`).

### 5.5 Hotel Reservations (optional)
| Table | Key columns |
|---|---|
| `room_types` | id, property_id, name, base_rate, max_guests |
| `rooms` | id, room_type_id, number, floor, occupancy (VACANT / OCCUPIED), cleanliness (DIRTY / CLEAN / OOO), ooo_reason?, ooo_until? |
| `room_status_log` | id, room_id, field (OCCUPANCY / CLEANLINESS), from_status, to_status, changed_by, changed_at |
| `guests` | id, full_name, nic_passport, nationality, phone, email, id_type (NIC / PASSPORT; required at check-in) |
| `meal_plans` *(v1.2)* | id, code (RO / BB / HB / FB), name, includes_breakfast, includes_lunch, includes_dinner, **supplement_per_person** (LKR per person per night, RO = 0), is_active |
| `reservations` | id, guest_id, reservation_no, source (WALK_IN / PHONE / OTA), check_in_date, check_out_date, adults, status (BOOKED / IN / OUT / CANCELLED), rate, deposit, room_type_id, room_id? (pre-assigned), source_detail, deposit_method, deposit_ref?, notes, **meal_plan_id** → meal_plans, **prepaid_by_channel** (bool, e.g. Booking.com already collected), **meal_supplement** (per night, frozen at booking = supplement × adults) |
| `stays` | id, reservation_id, room_id, checked_in_at, checked_out_at, status (IN_HOUSE / CHECKED_OUT), extra_guests |
| `folios` | id, stay_id (unique), status (OPEN / CLOSED), balance |
| `folio_lines` | id, folio_id, type (ROOM / POS / EXTRA / PAYMENT / CORR), description, amount, tax_amount, **order_id? → POS**, reverses_line_id?, created_by, created_at, posted_by_system (night audit), source_ref (bill no.) |

### 5.6 Reports
| Table | Key columns |
|---|---|
| `daily_summaries` | id, business_date, data (jsonb), emailed_at |

Reports read live data through **SQL views** (e.g. `v_daily_sales`, `v_stock_value`, `v_shift_summary`,
`v_audit_events`). Only `daily_summaries` is stored, as a snapshot for the owner email.

### 5.7 Cross-module links
| From | To | Why | Nullable |
|---|---|---|---|
| `prep_stations.stock_location_id` *(v1.2, replaces `outlets.stock_location_id`)* | Store `stock_locations` | Sales deduct recipe stock from the location where the dish is **made** | No |
| `bills.stay_id` *(v1.2)* | Hotel `stays` | A bill for an in-house guest (charge to room) | **Yes** |
| `recipes.item_id` | Store `items` | Menu item → stock items it consumes | No |
| `orders.stay_id` | Hotel `stays` | Room service / charge to room | **Yes**: empty when Hotel is OFF |
| `payments.folio_id` | Hotel `folios` | Payment against a guest bill | **Yes** |
| `folio_lines.order_id` | POS `orders` | Folio line created from a POS bill (one line per outlet section) | **Yes** |

### 5.8 Operating setup (Super Admin only · v1.2)
These options decide **how a hotel works**. They live in `tenant_operating_settings` (versioned) or on `outlets` / `prep_stations`, and only Super Admin can change them (W14). The hotel owner sees them read-only. Super Admin can save a change at any time and chooses **Apply now** or **Schedule for the next night audit**. If shifts or orders are open, a warning dialog lists them and needs a confirm tick. Open orders, tabs, bills and shifts keep the version they started with (`setup_version_id`); only new ones use the new version.

| # | Option | Values | Default | Stored in |
|---|---|---|---|---|
| A1 | Where an outlet is paid | Own cashier / Main cashier (pick outlet) | Own cashier | `outlets.billing_outlet_id` |
| A2 | Waiters may take payment | Yes (own cash bag = own shift) / No | No | operating settings |
| A3 | Owner-operator mode (one person, no PIN switching) | On / Off | Off | operating settings |
| A4 | Charge to room allowed | Per outlet | On (Hotel ON) | `outlets.room_charge_allowed` |
| A5 | Menu prices include taxes | Yes / No | No | operating settings |
| A6 | Taxes and charges per outlet type | Uses `taxes.applies_to` | Same everywhere | `taxes` (rates stay owner-editable) |
| A7 | Cash rounding | None / 1 / 5 / 10 LKR | None | operating settings → `bills.rounding` |
| B1 | Shared menu items across outlets | Always on (model) | — | `menu_item_outlets` |
| B2 | Meal plans (RO / BB / HB / FB) | On / Off | On if Hotel ON | operating settings + `meal_plans` |
| B3 | Driver / guide meals | On / Off | Off | operating settings → `order_items.price_reason` |
| B4 | Ticket printing per station | On / Off | On | `prep_stations.print_enabled` |
| B5 | Prep stations | List (Kitchen, Bar, Juice bar…) | Kitchen + Bar | `prep_stations` |
| B6 | Service mode | Table / Quick service, per outlet | Table | `outlets.service_mode` |
| B7 | Staff meals through POS | On / Off | On | `order_items.price_reason` |
| C1 | Stock mode | Simple (one location) / Multi-location | Multi | operating settings |
| C2 | Nightly bar bottle count | On / Off | On if Bar ON | operating settings |
| C3 | Blind counts | On / Off (the limit **amount** stays owner-editable) | On | operating settings |
| D3 | Channel-prepaid bookings | On / Off | Off | operating settings → `reservations.prepaid_by_channel` |
| D4 | Room rate basis | Per room / Per person | Per room | operating settings |
| A8 | City ledger (company accounts) | — | — | **Stage 2** |

Complimentary items (A9) use `order_items.price_reason = COMPLIMENTARY` with a Manager PIN. They are always available, so they are not a setting.

---

## 6. User flows

Notation (Penpot legend): green pill = start, action = white box, system = blue box,
decision = yellow diamond, dark pill = success end, red pill = stopped end. Each flow uses swimlanes by role.

### F0 · Super Admin: module ON / OFF
Lanes: Hotel Owner · Super Admin · System
1. Owner asks us to add or remove Bar / Hotel.
2. Super Admin opens the tenant and flips the module switch.
3. **OFF:** `enabled = false`, menus hidden, API returns 403, data kept.
   **ON:** `enabled = true`; the first time, default roles & permissions are created.
4. Audit log written (who, when, which module).
5. Users refresh, and the menus appear or disappear.

### F1 · Store IN / OUT
Lanes: Store Keeper · Kitchen / Bar · Manager · System
- **A. GRN (stock in):** goods arrive → create GRN (supplier, items, qty, cost) → if it doesn't match the delivery note, enter only what arrived and note the shortage → post → movement IN at Main Store, average cost updated.
- **B. Issue:** Kitchen / Bar needs items → issue Main Store → Kitchen / Bar → if stock is short, issue only what is available → post → OUT of Main Store, IN to the outlet location.
- **C. Sales deduction (automatic):** a bill paid in the Restaurant or Bar POS → recipe quantities deducted from the location of each item's **prep station** (v1.2), so food sold at the bar comes out of Kitchen stock. Low-stock alert when qty ≤ reorder level.
- **D. Adjustment:** wastage / damage / count difference → record the item, qty and reason → above the value limit, a Manager approves with PIN → ADJUST movement + audit log.

### F2 · Restaurant order
Lanes: Waiter · Kitchen · Cashier · System
1. Open order: table, takeaway, or room service\*.
2. Add items + notes → send to kitchen → KOT prints (only new items).
3. Kitchen cooks from the KOT → waiter serves → more items? Repeat.
4. Cashier prints the bill (tax, service charge, LKR / USD).
5. Charge to room\*? → posted to the guest folio. Otherwise take payment (cash / card / transfer, LKR / USD, split).
6. Order closed, payment recorded in the shift, stock deducted by recipe.

**Billing mode (v1.2, set by Super Admin):** with **own cashier**, steps 4–6 happen at each outlet. With **main cashier**, the Bar (or another outlet) only sends its orders to the main cashier:
- Its tabs join the guest's bill automatically when linked to a table or room.
- Name-only tabs wait in "Unbilled tabs".
- The main cashier prints **one bill with a section per outlet** and takes one payment.

**Meal plans (v1.2):** for an in-house guest on BB / HB / FB, the cashier can mark covered dishes "Included in plan". The price becomes 0 and the list price is kept, so stock and reports stay correct.

Rules: a cashier must open a shift (float) before taking payments and close it with a **blind cash count**.
Removing an item after its KOT has printed needs a **Manager PIN + reason**. Discounts need permission. Everything is logged.
\* Only when Hotel is ON and the guest is in-house.

### F3 · Bar management (optional)
Lanes: Customer · Bartender · Manager · System
- **A. Serving:** run a tab (name or room no.\*) or a quick sale → add drinks (shot 30 ml / bottle / cocktail) → optional bar ticket → close the tab: pay or charge to room\* → ml deducted from bar stock. Food ordered at the bar prints in the kitchen and is deducted from Kitchen stock, but stays on the bar tab. In **main cashier** mode the bartender cannot take payment: the tab is sent to the main cashier, and joins the table's or room's bill automatically when linked to one.
- **B. Nightly bottle count:** count full + open bottles → expected vs counted → variance per item → above the limit, Manager investigates and approves the adjustment (PIN) → ADJUST movement + audit log.

### F4 · Hotel reservations (optional)
Lanes: Guest · Front Desk · Housekeeping · System
- **A. Reservation:** check the room board → room free? If yes, create the reservation and take a deposit (room blocked for those dates). If no, offer other dates.
- **B. Check-in & stay:** ID / passport, assign a clean room → stay created, room OCCUPIED, folio opened → room charge posted nightly. POS charges to the room are posted here.
- **C. Check-out:** review the folio → take any balance due (LKR / USD, split) → print the invoice → folio closed, room DIRTY → Housekeeping marks it CLEAN → room is VACANT + CLEAN.

Stage 1 simplifications: no online channels, no room inspection step, no automatic late check-out fees.

### F5 · Reports
Lanes: Report User · System
- **On demand:** open Reports → only reports from **enabled** modules that the user may see → pick a report + filters (dates, outlet, currency) → table + chart → drill down / export PDF or Excel.
- **Nightly:** at a set time, the owner is emailed a summary (sales, cash differences, voids, low stock).

Stage 1 report list: sales by day / outlet / item · payments by method · shift Z-reports & cash
differences · voids & discounts · stock on hand & value · stock movements · low stock ·
bar variance\* · occupancy & room revenue\* (\* only when that module is ON).

---

## 7. Default roles (Stage 1)

| Role | Main modules |
|---|---|
| Owner | Everything, including users & roles and all reports |
| Manager | Approvals (voids, discounts, adjustments, shift close), reports |
| Cashier | POS payments, shifts |
| Waiter / Steward | Orders, send KOT. **No Dashboard access, ever**: after sign-in they land on the POS table map |
| Bartender | Bar tabs, bottle count (Bar ON) |
| Store Keeper | GRN, issues, adjustments, counts |
| Front Desk | Reservations, check-in / out, folio (Hotel ON) |
| Housekeeping | Room cleanliness status (Hotel ON) |

The kitchen has no login in Stage 1; it works from printed KOTs. Tenants can edit roles or create new ones.

---

## 7a. Decisions made during wireframing (Penpot page 06)

| # | Decision | Date |
|---|---|---|
| W1 | All screens are designed for **1440×900**, including POS and Bar | 2026-12-20 |
| W2 | Waiters never get the Dashboard; they land on the POS table map | 2026-12-20 |
| W3 | Turning a module OFF or suspending a hotel requires a **reason** (audit log) | 2026-12-20 |
| W4 | Taxes & charges are **fully customisable** per hotel: name, rate, order, applies to (Restaurant / Bar / Rooms), calculated on, active, and **show on customer bill** (hidden lines are still calculated and reported) | 2026-12-20 |
| W4a | A tax/charge switched to "not on bill" is **absorbed by the hotel**: the customer is not charged and does not see it; it is still calculated on every bill and recorded for tax reports | 2026-12-21 |
| W5 | Menu prices are entered **excluding** taxes by default; "including" is an option | 2026-12-20 |
| W6 | **Business day cut-off is set by each hotel** (any time, e.g. 00:00 or 04:00); a change applies from the next business day | 2026-12-20 |
| W7 | Users are invited by email and set their own password and a 4–6 digit approval PIN; users are deactivated, never deleted | 2026-12-20 |
| W8 | One reason list for stock differences: WASTAGE / SPILLED / SPOILED / DAMAGED / OVER_POUR / STAFF_MEAL / COUNT_ERROR / SUSPECTED_LOSS / OTHER | 2026-12-21 |
| W9 | All setup data (items, suppliers, menu, tables, rooms, guests…) uses **one list + drawer-form pattern** (W-29); only special screens get their own wireframe | 2026-12-21 |
| W10 | Night audit runs **automatically** at the business-day cut-off; warnings never block room charges; it never posts twice; no automatic no-show charge in Stage 1 (W-31) | 2026-12-21 |
| W11 | Where a ticket prints is decided by the item's prep station (v1.2: `menu_items.prep_station_id`), not by the outlet, so food ordered at the bar prints in the kitchen (W-32) | 2026-12-21 |
| W12 | Printing in Stage 1 = browser print to the default thermal printer (kiosk mode); KOT reprint if the printer was offline | 2026-12-21 |
| W13 | Guest invoice hides correction pairs and absorbed taxes; they stay in the folio history and tax reports (W-33) | 2026-12-21 |
| W14 | **Operating setup is Super Admin only.** Structural options (outlet payment point: own cashier vs main cashier, meal plans, stock mode, kitchen stations, etc.) are set on Super Admin › Tenant detail. The owner sees them read-only. Changes are audited and can be saved at any time: Super Admin chooses **Apply now** or **Schedule for the next night audit** (usually on the owner's request). If shifts or orders are open, a warning dialog lists them and needs confirmation. Open orders, tabs, bills and shifts keep the setup version they started with. The owner keeps day-to-day values (tax rates, prices, approval-limit amount, cut-off). Full option list in §5.8. | 2026-12-21 |
| W15 | **Two billing modes per outlet:** own cashier, or main cashier (one bill with outlet sections, one payment; the bartender sends tabs to the cashier) | 2026-12-21 |
| W16 | **Stock follows the prep station:** recipes are deducted from the location where the dish is made; revenue stays with the selling outlet | 2026-12-21 |
| W17 | **One menu item, many outlets** (`menu_item_outlets`), with an optional price per outlet | 2026-12-21 |
| W18 | **Zero-price reasons** on order lines: Included in plan (meal plans), Complimentary (Manager PIN), Driver meal, Staff meal. The list price is kept for reports | 2026-12-21 |
| W19 | **Meal-plan pricing:** nightly rate = room-type base rate + meal-plan supplement × adults (e.g. Deluxe 18,000 + BB 2 × 2,500 = 23,000). The supplement is frozen on the reservation. The night audit posts one ROOM line per night, and `folio_lines.meal_plan_amount` keeps the food part for reports | 2026-12-22 |
| W20 | **Late check-out / early check-in:** no automatic fee in Stage 1. Front desk adds an EXTRA folio line ("Late check-out") and types the amount | 2026-12-22 |
| W21 | **Housekeeping works on a phone:** W-25 has a phone layout (one column of large cards). All other screens are designed at 1440 × 900 | 2026-12-22 |
| W22 | **Folio POS lines follow the bill:** one folio line per charged bill (e.g. "Bill R-1042 · Restaurant + Bar"), not one per outlet. Clicking opens the bill with its outlet sections | 2026-12-22 |
| W23 | **Turning a module OFF warns about open work:** the confirm dialog lists in-house guests, open folios, open orders or tabs, and needs a confirm tick plus a reason (same pattern as W14). The owner is emailed | 2026-12-23 |
| W24 | **New permissions (v1.2):** Mark "Included in plan", Complimentary item ⚠, Receive bar tabs (main cashier), Change room rate ⚠, Correct folio lines ⚠ | 2026-12-23 |
| W25 | **New reports:** Zero-price lines (in plan, complimentary, staff and driver meals, with list prices) and Taxes & service charge (per day, for VAT / SSCL filing). Payments in reports and the owner email include SC and VAT, so they add up to more than net sales | 2026-12-23 |
| W26 | **Night audit gets two steps:** check for unbilled bar tabs (main-cashier mode) and apply any setup version scheduled for the night audit (E23) | 2026-12-23 |

## 7b. ER diagram changes from wireframing (✅ applied as v1.1)

Found while wireframing and applied to the Penpot ER diagram (S2) as v1.1. The old version is kept as a hidden backup board. Simplification: E13 `orders.tab_opened_at` was not added; `orders.opened_at` already covers it.

| # | Change | From screen |
|---|---|---|
| E1 | `taxes`: add `type` (TAX / CHARGE), `applies_to` (Restaurant / Bar / Rooms), `calculated_on`, `sort_order`, `show_on_bill` (false = absorbed by hotel). Service charge moves here from `tenant_settings` | W-09 |
| E2 | `tenant_settings`: add logo, display_name, legal_name, vat_no, address, phone, email, `prices_include_tax`, `business_day_ends_at`, receipt_footer, paper_width | W-09, W-10 |
| E3 | New `exchange_rates` (tenant_id, currency, rate, set_by, set_at): rate history | W-09 |
| E4 | `users`: add `pin_hash`, status INVITED; invite token with expiry | W-07 |
| E6 | `stock_documents`: add `supplier_ref` (invoice / DN no.), `received_by` (text), `doc_date`, `remarks`, `blind_count` (bool) | W-12, W-13, W-14 |
| E7 | `stock_document_lines`: add `expected_qty`, `counted_qty`, `reason` (WASTAGE / SPOILED / DAMAGED / STAFF_MEAL / COUNT_ERROR / SUSPECTED_LOSS / OTHER), `note` | W-14 |
| E8 | `tenant_settings`: add `adjustment_approval_limit` (value above which a Manager PIN is needed) | W-14 |
| E9 | `dining_tables`: add `area` (Indoor, Garden…); `menu_items`: add `is_sold_out`; `orders`: add `guests`, `bill_printed_at`, `discount_reason`, `discount_approved_by` | W-15, W-16, W-17 |
| E10 | `payments`: add `reference` (card approval code / transfer ref), `change_given` (LKR) | W-17 |
| E11 | `shifts`: add `opening_float_usd`, `counted_cash_usd`, `difference_reason`; new `shift_cash_counts` (shift_id, currency, denomination, qty) | W-18 |
| E12 | `tenant_settings`: add `cash_difference_tolerance` | W-18 |
| E13 | `items`: add `count_nightly` (bool) and `bottle_size_ml`; `orders`: add `tab_opened_at` (long-open tab warning); bottle counts reuse `stock_documents.type = COUNT` with open-bottle ml on `stock_document_lines` | W-19, W-20 |
| E14 | `reservations`: add `room_type_id`, `room_id` (pre-assigned, nullable), `source_detail`, `notes`, `deposit_method/ref`; `stays`: add `extra_guests` text; `guests`: id doc required at check-in; `rooms`: add `ooo_reason`, `ooo_until`; new `room_status_log` (room, from, to, by, at) | W-21 – W-25 |
| E15 | `folio_lines`: add `posted_by_system` (night audit) and `source_ref` (bill no.); `tenant_settings`: night-audit time | W-24 |
| E5 | Bills store the tax lines/rates used (e.g. `order_taxes`: order_id, tax name, rate, amount, absorbed), so rate changes never alter old bills | W-09 |

## 7c. ER diagram changes for the operating setup (v1.2)

From the billing-scenario review on 2026-12-21. 44 → 49 tables.

| # | Change | Why |
|---|---|---|
| E16 | New `tenant_operating_settings` (versioned, Super Admin only); `prices_include_tax` moves here from `tenant_settings` | W14, §5.8 |
| E17 | `outlets`: add `billing_outlet_id`, `service_mode`, `room_charge_allowed`; remove `stock_location_id` | A1, A4, B6, W16 |
| E18 | New `bills` (one bill → many orders, across outlets); `orders.bill_id`; bill-printed time, discount, rounding and `payments.bill_id` move to the bill | W15 |
| E19 | New `prep_stations` (printer, print_enabled, stock_location_id); `menu_items.prep_station_id` and `kots.prep_station_id` replace the station enums | W11, W16, B4, B5 |
| E20 | New `menu_item_outlets`; `menu_items` loses `category_id` and gets `base_price` | W17 |
| E21 | New `meal_plans`; `reservations`: add `meal_plan_id`, `prepaid_by_channel` | B2, D3 |
| E22 | `order_items`: add `list_price`, `price_reason`, `price_approved_by` | W18 |
| E23 | `tenant_operating_settings`: `effective_from` replaced by `version_no`, `status`, `apply_mode`, `applied_at`, `open_shifts_at_save`. Each version holds a full snapshot, including per-outlet values (A1, A4, B6) and prep stations (B4, B5); applying a version copies them onto `outlets` / `prep_stations`. `orders`, `bills`, `shifts`: add `setup_version_id` → tenant_operating_settings, so open work keeps the version it started with | W14 (revised 2026-12-21) |
| E24 | `meal_plans`: add `supplement_per_person`; `reservations`: add `meal_supplement`; `folio_lines`: add `meal_plan_amount` | W19 (2026-12-22) |

## 8. Assumptions to confirm

1. Bar is a second POS outlet with its own menu and tabs. Whether it has its **own cashier** or sends bills to the **main cashier** is an operating-setup choice made by Super Admin (W15). It is not a separate system.
2. Store has three default locations: Main Store, Kitchen, Bar. The kitchen and bar receive stock only through an **issue**.
3. Charge-to-room exists only when the Hotel module is ON, and only the cashier can do it.
4. One property per tenant in the UI; the data model already supports more.
5. `tenants.slug` holds the subdomain (it could be renamed `subdomain`).

## 9. Open questions / risks

- **KOT printing from a browser:** use the browser print dialog to a default thermal printer, or a small local print agent later. To be decided in the architecture phase.
- **Internet dependency:** no offline mode, so advise a 4G backup router.
- **Pricing:** what the optional modules cost, the trial length, and plan names.

## 10. Next steps

1. ✅ Blueprint approved.
2. ✅ **Phase 3: wireframes approved 2026-12-21.** Page 06 holds 33 screens (W-01 – W-33) in 9 batches plus state boards; ER diagram v1.1 matches them.
   Decided 2026-12-23 (Phase 5): store adjustment approval limit LKR 5,000 by default (owner-editable); blind counts On by default. (Complimentary → W18 / A9; late check-out → W20.)
3. Phase 4: hi-fi UI — approved 2026-12-23 (page 08 Super Admin, page 09 tenant app) → **Phase 5 review — approved 2026-12-23; clickable prototype ready for user walkthrough** (see 04-phase5-review.md) → Phase 6–7: detailed architecture and dev plan → Phase 8: build.
   No code is written until the designs are approved.
