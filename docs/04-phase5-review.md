# Phase 5 — Design review

Date: 2026-12-23 · Scope: Penpot page 08 (Super Admin), page 09 (tenant app), page 10 (ER v1.2)

The review checked that all screens tell one consistent story (Hotel DEF, business day Mon 21 Dec 2026), that the numbers add up across screens, and that each screen follows the rules in the blueprint.

## 1. Cross-screen checks that passed

| Check | Screens | Result |
|---|---|---|
| Table 4 has 4 guests | W-15, W-16, W-17, W-32 | ✓ (W-32 was fixed) |
| Bill R-1042 = order #2318 (10,000) + Bar 1,800 → 15,316.40 | W-16, W-17, W-19, W-10 receipt | ✓ |
| Bar variance −1,080 | W-20, W-28 | ✓ |
| Low-stock count 5 | W-02, W-11 | ✓ |
| Sales today 172,980 | W-02 | ✓ |
| Store quantities and documents | W-11 – W-14 | ✓ |
| Folio F-0212: 154,861.40 charged, paid in full | W-24, W-33 | ✓ |
| Night audit 450,406 (room 312,000 + meal plans 35,000 + tax 103,406) | W-31 | ✓ |
| Day payments 224,528.04 | W-18, W-28 | ✓ (after the fixes below) |

## 2. Problems found and fixed

| # | Problem | Fix |
|---|---|---|
| 1 | The Hotel ABC bar variant showed a room tab ("Room 12 · Ms Smith"), but ABC has no Hotel module | The tab is now "B3 · Sunil"; the "In-house" badge is hidden |
| 2 | Room 12's room service and bar tab never reached her folio (W-24) | Room service and the bar tab moved to Room 7 · Mr Perera (W-15, W-18 A, W-19) |
| 3 | W-16 said "Order R-1042" (that is a bill number) | Changed to "Order #2318" |
| 4 | W-20 (Hotel DEF bar) showed its own shift, but in main-cashier mode the bar has no shift | Pill now reads "Payments · Main cashier"; Shift tab removed; chart hint no longer mentions a bar shift |
| 5 | W-32 said 3 guests | Changed to 4 guests |
| 6 | W-17 charge-to-room showed folio balance 45,092 | Changed to 54,827 (3 nights × 26,609 − 25,000 deposit) |
| 7 | W-18 shift #145 opened at 16:00, but the Super Admin warning lists it as open at 10:40; its totals did not match the day | Opened 10:00 (before setup v4, so it keeps v3 with no cash rounding). Card 84,198.04; drawer expected 73,540.00 (float 10,000 + cash 63,540), counted 73,040.00, short 500; new note counts. Title "Shift #145 · Restaurant + Bar" |
| 8 | W-28 email payments did not match W-18 | Card 84,198.04 · Cash LKR 63,540.00 → total 224,528.04 |
| 9 | W-11 said "Arrack 750 ml"; other screens say "Old Arrack 750 ml" | Renamed |
| 10 | W-10b (owner's read-only setup) showed v3 and no rounding | "Setup v4 · in effect since Mon 21 Dec 2026, 10:42"; cash rounding "Nearest 10 LKR (cash only)" |
| 11 | ER did not show decision E24 | Added meal_plans.supplement_per_person, reservations.meal_supplement, folio_lines.meal_plan_amount (page 10) |

## 3. Accessibility and usability checks

- Muted text contrast is about 5:1 (passes WCAG AA for normal text).
- Warning (amber) text on its light background passes AA.
- POS touch targets are at least 44 px.
- Housekeeping (W-25) has a phone layout.

## 4. Open items — need your decision

1. **Empty, loading, error and offline states.** Most screens show only the "full" state. Proposal: one patterns board on page 07 (empty list, skeleton loading, error banner with retry, "offline — orders saved on this device" bar for POS) that all screens follow, instead of drawing each state per screen.
2. **POS tablet sizes.** POS is drawn at 1440 wide. Proposal: also check 1280×800 and 1024×768 (common Android tablets) during build, without new drawings now.
3. **W-16 void dialog vs W-17 bill.** W-16 shows a void on order #2318 while W-17 bills the full 10,000. Proposal: label the W-16 dialog as a "what-if" example (the void is cancelled), so the story stays consistent.
4. **Still-open defaults:** store adjustment approval limit, and whether blind counts are on by default.

## 4a. Decisions (approved 2026-12-23)

| # | Decision |
|---|---|
| D1 | Empty, loading, error and offline states: one shared patterns board on page 07 that all screens follow (to draw) |
| D2 | POS tablet sizes 1280×800 and 1024×768 are checked during the build; no extra drawings now |
| D3 | The W-16 void dialog is a "what-if" example; the board is renamed and labelled on page 09 |
| D4 | Store adjustment approval limit defaults to LKR 5,000 (owner can change it under Settings › Stock locations); blind counts are On by default |

## 4b. Clickable prototype (2026-12-23)

All prototype flows are on Penpot page **11 · Prototype flows**. The design screens on pages 08 and 09 have no prototype links.

- Page 11 has two sections, Super Admin (3 flows) and Tenant app (23 flows), with one row per flow.
- Each row has a title, a one-line description, a short name above each screen, and → arrows between screens.
- In Play mode the main button goes to the next step, Cancel or Back goes to the previous step, and the last step returns to the start.
- The screens on page 11 are detached copies. If a design screen on page 08 or 09 changes, its copies are rebuilt.

Flow names start with the module, written like "Bar · Nightly bottle count":

- **Super Admin:** Create a new hotel (tenant) · Change operating setup while the hotel is open · Turn a module OFF
- **Sign in:** Sign in and open the dashboard
- **Restaurant:** Take an order, bill it, charge to room · Remove an item already sent to the kitchen (what-if) · Cashier closes the shift
- **Bar:** Send a tab to the main cashier (Hotel DEF) · Nightly bottle count · Own cashier variant (Hotel ABC)
- **Hotel:** New reservation · Check a guest in · Check a guest out · Night audit · Housekeeping marks rooms clean
- **Store:** Receive goods (GRN) · Check an item's stock card · Issue stock to the kitchen · Stock count with approval · Edit an item
- **Menu:** Menu item & recipe
- **Reports:** Sales by day · Daily owner email
- **Users & roles:** Invite a user, check permissions · Menus per hotel & role
- **Settings:** Branding, taxes and operating setup

## 5. Next step

After approval → Phase 6: detailed architecture and database design (from ER v1.2 + E24).
