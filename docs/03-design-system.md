# 03 · Design System (Phase 4)

Source of truth: Penpot page **07 · Design System**, board "DS · 01 Foundations".
The library has 34 colours, 11 text styles, and token set `light` with 48 tokens.

## Decisions (2026-12-21)

| # | Decision |
|---|---|
| DS1 | Colour theme = **Atlassian (Jira) light theme**, values taken from the official `@atlaskit/tokens` 20.17.0 package (2024 brand refresh). Primary = brand blue `#1868DB`. *(Replaced the first choice, deep teal, at the user's request.)* |
| DS2 | Font **Inter**; money uses tabular numbers (`font-variant-numeric: tabular-nums`), is right-aligned and shows 2 decimals |
| DS3 | **Light mode only** in Stage 1; tokens are named so a dark set can be added later (Atlassian has a matching dark theme) |
| DS4 | Product name stays the placeholder **YourApp / yourapp.lk** |
| DS5 | Token and component names **match shadcn/ui**, so Penpot maps 1:1 to `globals.css` / Tailwind |
| DS6 | Icons: **Lucide** (shadcn default), 20 px, stroke 1.75 |

## Colour tokens (shadcn name ← Atlassian token)

| Token | Hex | Atlassian source | Use |
|---|---|---|---|
| background / card | `#FFFFFF` | elevation.surface | Page, cards, tables, dialogs |
| foreground | `#292A2E` | color.text | Main text |
| primary / primary-hover / primary-foreground | `#1868DB` / `#1558BC` / `#FFFFFF` | background.brand.bold (+ hovered) | Main buttons, active menu, links |
| secondary | `#F0F1F2` | background.accent.gray.subtlest | Secondary buttons |
| muted | `#F8F8F8` | elevation.surface.sunken | Table heads, subtle backgrounds |
| muted-foreground | `#6B6E76` | color.text.subtlest | Hints, labels |
| accent / accent-foreground | `#E9F2FE` / `#1868DB` | background.selected / text.selected | Selected row, active nav |
| destructive | `#C9372C` | background.danger.bold | Delete, void, errors |
| border / input / ring | `#DDDEE1` / `#8C8F97` / `#4688EC` | accent.gray.subtler / border.input / border.focused | Lines, input borders, keyboard focus |
| success / -soft | `#4C6B1F` / `#EFFFD6` | text.success / background.success | Paid, posted, OK |
| warning / -soft | `#9E4C00` / `#FFF5DB` | text.warning / background.warning | Low stock, differences |
| danger-soft | `#FFECEB` | background.danger | Error background |
| info / -soft | `#1558BC` / `#E9F2FE` | text.information / background.information | Info, booked |
| room: booked, in-house, clean, dirty, out-of-order | `#CFE1FD`, `#EED7FC`, `#EFFFD6`, `#FCE4A6`, `#DDDEE1` | accent blue / purple subtler, lime subtlest, orange / gray subtler | Room board and housekeeping |
| chart: restaurant, bar, rooms, other | `#357DE8`, `#F68909`, `#BF63F3`, `#8C8F97` | chart.categorical 1 / 4 / 3, chart.neutral | The same colour means the same module in every chart |

Note: Atlassian's `color.border` is semi-transparent (`#0B120E24`). We use the solid equivalent `#DDDEE1` so borders look the same on any background.

## Type scale (Inter)

| Style | Size / line height · weight | Use |
|---|---|---|
| display | 30/36 · 700 | KPI numbers |
| h1 · page title | 24/32 · 700 | Page titles |
| h2 · card title | 20/28 · 600 | Card titles |
| h3 · section | 16/24 · 600 | Section headings |
| body / body-medium | 14/20 · 400 / 500 | Default text |
| small | 13/18 · 400 | Secondary text |
| caption | 12/16 · 400 | Meta, hints |
| label-caps | 11/16 · 600 · uppercase | Column headers, section labels |
| pos · tile | 16/22 · 600 | POS menu tiles |
| pos · total | 28/34 · 700 | Bill totals |

## Space, shape, size

- Spacing uses a 4-point grid: 4, 8, 12, 16, 24, 32, 48.
- Corner radius: 6 (sm), **8 (default, `--radius: 0.5rem`)**, 12 (cards), full (badges).
- Elevation:
  - **flat** (border only): cards and tables
  - **raised** (`0 4 12 / 8%`): dropdowns and toasts
  - **overlay** (`0 16 40 / 16%`): dialogs and sheets
- Controls: 40 px in the back office, 36 px compact, **48 px on POS / Bar** (touch).

## Components (step 4.2 · Penpot page 07, board "DS · 02 Components")

Each Penpot component is named after its shadcn/ui equivalent, so the code and the design use the same words. All colours are linked to the library tokens.

| Group | Penpot component | shadcn / code equivalent |
|---|---|---|
| Button | `Button / {primary, secondary, outline, ghost, destructive}` × `{sm 36, md 40, pos 48}` | `<Button variant size>` |
| Form | `Input/{default, focus, error, disabled, placeholder}`, `Select/default`, `Field/{default, error}` | `Input`, `Select`, `Form` + `FormMessage` |
| Form | `Checkbox/{on, off}`, `Switch/{on, off}` | `Checkbox`, `Switch` |
| Status | `Badge/{neutral, info, success, warning, danger, primary}` | `Badge` (custom variants) |
| Status | `Room status/{in-house, booked, clean, dirty, out-of-order}` | `Badge` with room-status colours |
| Navigation | `Sidebar item/{default, active, section label}`, `Tabs/default`, `Page header/default` | `Sidebar`, `Tabs`, app-level `PageHeader` |
| Containers | `Card/default`, `KPI card/default`, `Table/{header, row, selected}` | `Card`, `Table` (TanStack data table) |
| Overlays | `Dialog/default`, `Sheet/right · 420`, `Toast/{success, error}` | `Dialog`/`AlertDialog`, `Sheet`, `Sonner` toast |
| POS | `POS / Menu tile/{default, in order, sold out}` | custom `MenuTile` |
| POS | `POS / Table card/{free, occupied, bill printed}` | custom `TableCard` |
| POS | `POS / Order line/{sent, sent with note, new}` | custom `OrderLine` |
| POS | `POS / PIN pad/default` | custom `PinPad` (manager approval) |

Rules:
- **Sent order lines are locked.** They show a 🔒 and the KOT number. Removing one needs a VOID with a reason, and possibly a Manager PIN.
- **Numbers in tables are right-aligned** and use tabular figures.
- **Destructive actions** always go through a Dialog that asks for a reason.

## Screen decisions (step 4.3)

- **DS7 · Table naming (2026-12-21):** a table card shows a small grey **TABLE** label above a big number (not the short code "T4"). Order headers say "Table 4". The number matches the stand on the physical table, and the hotel can rename tables in Settings › Outlets & tables.
- **DS8 · Icons (2026-12-21):** Lucide (the icon set shadcn/ui ships with), 20 px, 2 px stroke, muted-foreground. The active nav icon is primary blue. The Sidebar item component has an empty 20 px icon slot.
- **DS9 · App shell (2026-12-21):** white 248 px sidebar and white 64 px top bar over a #F8F8F8 content area, with white cards on top. Every back-office screen uses it. The POS is full-screen with no sidebar.
- **DS10 · Tabs vs segmented control:** underline **Tabs** switch between sections of a page (Stock on hand / Documents / Items / Suppliers). A **segmented control** switches a view or mode inside one screen (Tables / Orders, Count / Adjustment, LKR / USD).
- **DS11 · Data table:** grey header row with small-caps labels, 48 px rows, numbers right-aligned with tabular figures, first column medium weight, selected row in accent blue. Status is shown with a Badge. Document numbers are blue links.
- **DS12 · Document screen (GRN, Issue, Count):** title + status Badge + breadcrumb with the document no. Save draft (outline) and Post (primary) sit top right. Below that: a header card with the document fields, a lines card with editable rows, a total card (bottom right), and an info box explaining when stock changes. A line with an error gets a red row, an inline message and a one-click fix, and Post is disabled until it is fixed.
- **DS13 · Select chevron:** uses "▾" (Inter has this glyph). "⌄" is missing from Inter and rendered as a box.
