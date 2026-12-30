# DS HRMS Changes

Custom changes on top of Frappe HRMS for Digital Sweep. Everything custom
(DocTypes, pages, APIs, permissions, HRMS frontend overlays, biometric sync)
lives in this single app; stock `frappe`, `erpnext`, and `hrms` are never
edited directly — generated HRMS overlays are copied in on migrate/build by
`setup.py`.

Requires Frappe/HRMS `version-16` (Python ≥ 3.14).

## Installation

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app ds_hrms_changes
bench --site <site> migrate
bench build --app ds_hrms_changes
```

`after_install` runs `setup.install_setup` (install-app does not run
`after_migrate`, so fresh installs must be complete from `after_install`
alone). Every migrate also runs the `after_migrate` list in `hooks.py`:
custom fields, document types, native dashboard widgets, access control,
sidebar links, biometric setup, and the HRMS frontend overrides.

Server Scripts must be enabled in the bench's **common_site_config.json**,
otherwise the biometric Server Script fixtures exist but throw
`ServerScriptNotEnabled`:

```json
{ "server_script_enabled": 1 }
```

## Pages (Desk islands)

All dashboard pages are Frappe UI islands, styled by the shared
`ds_hrms_changes/page/dashboard-ui.css` (`dsd-*`) plus per-page scoped styles.

| Page | URL | Title | Roles |
| --- | --- | --- | --- |
| All Employees Dashboard | `/desk/all-employees-dashboard` | All Employees Dashboard | HR User, HR Manager, System Manager |
| Employee Track Record | `/desk/daily-attendance-dashboard` | Employee Track Record | HR User, HR Manager, System Manager |
| Employee Analytics | `/desk/performance/employee-analytics` | Employee Analytics | HR User, HR Manager, Employee, Employee Self Service, Employee Manager |
| Biometric Sync | `/desk/biometric-sync` | Biometric Sync | System Manager |

### All Employees Dashboard

Three tabs, with a **universal date filter** in the page header
(`Today` shortcut + `‹ date ›` + calendar popover) that drives **all tabs**
and is carried in `?date=`:

- **Today's Analytics** (default, first tab) — Daily statistics cards in
  four uniform groups (Attendance / Leave / Timing / Requests pending
  approval, 4 cards each, tinted icon chips), half-width **Today's status
  mix** donut + **Employees on leave — next 7 days** list, and a live
  timeline chart of today's check-ins/outs on a 24h axis.
- **Overall Analytics** — Overall statistics cards (Workforce / Leave /
  Timing / Activity groups), Headcount-by-department donut and
  Employees-by-designation donut (clicking a legend row filters
  Employee Level Analytics), and the **Monthly Attendance Sheet**
  (selected-date month; Present green, Leave red, Comp Off yellow,
  Half Day blue; the selected day is highlighted by default and follows
  the header date; rows/dates are Excel-style selectable with a soft
  row+column crosshair and keyboard navigation).
- **Employee Level Analytics** — long search bar + department dropdown,
  profile cards only (photo, first+last name, department, first
  check-in/last checkout, Worked/Sessions/Out time). Clicking a card opens
  the Employee Track Record **popup for the selected date**.

### Employee Track Record

Individual-employee view (`EmployeeTrackRecord.vue`, shared by the
standalone page and the All Employees popup):

- Header filters at the **end of the bar**: `← Back` (returns to All
  Employees preserving date + department), calendar **Date** picker
  (`‹ ◫ date ›` popup), **Department**, **Employee** — all synced in the
  URL (`?employee=&date=&department=`).
- Profile banner + in-card KPIs; **Overview** tab (Today's Timeline paired
  IN/OUT pills, Weekly Timesheet with Table/Bars toggle, Monthly Overview
  calendar) and **Analytics** tab (full-year Monthly Trend bar chart of
  average worked hours per present day).
- Opening it from Employee Level Analytics shows the **selected date**.

### Employee Analytics

Per-employee analytics by year/month (calendar picker in the header):

- **Analytics Overview**: KPI groups (Attendance / Timing / Hours /
  Manual Requests & Overtime) with tinted icon chips, Quick Links
  (Employee Check-Ins, Leave Applications, Salary Slips, Overtime
  Requests, Attendance, Goals, KRA, plus the Request Manual Attendance
  action), 12 uniform month calendars with all counts
  always shown, leave-balance utilisation gauge, Attendance Overview and
  Monthly Overview charts.
- **Today's Overview**: tab-local date filter (independent of the
  year/month filter) with summary stats, a paired-pill **Today's
  Timeline** (IN →← OUT, worked/pending duration) and a **Detailed
  punches** table for the selected day.
- **Employee details**: contact, employment, family, and document summary
  (required documents incl. Offer Letter).

## APIs (`ds_hrms_changes/api/`)

Whitelisted methods; HR-only endpoints call `_require_hr()`, per-employee
endpoints call `_check_employee_access()`.

- `employee_dashboards.get_all_employees_dashboard(date, sheet_month_offset)`
  — today's/selected day's workforce state for all active employees:
  live Present/marked from first IN punch, live Late vs shift start+grace,
  pending-request counts (manual/leave/overtime), next-7-days leave list,
  overall timing aggregates, today's timeline events, and the monthly
  attendance sheet for the sheet month. Future dates are rejected.
- `employee_dashboards.get_employee_time_tracking(employee, date, week_offset, month_offset)`
  — one employee's day/week/month aggregates plus `analytics` (month /
  quarter / year series with `avg_worked_mins` per present day).
- `employee_dashboards.get_daily_dashboard(date)` — single-date picture
  across employees (attendance + live check-ins).
- `employee_drone_view.get_drone_view(employee, year, month)` — Employee
  Analytics payload (profile, events, KPIs, leaves, manual-request quota,
  overtime summary, today summary).
- `employee_drone_view.get_employee_day_timeline(employee, date)` —
  detailed day timeline for Today's Overview: punches, paired sessions,
  worked/out minutes. Future dates rejected.
- `employee_drone_view.get_employee_options()` / `get_years()` — pickers.
- `biometric.*` — ESP32/R307 device protocol (see below).
- `manual_attendance.*`, `leave_actions.*` — manual attendance and leave
  actions used by the pages.

Hard-coded exclusions apply everywhere (pickers, counts, dashboards):
`Developer`, `Girish Rameshbhai Lakhani`, `Administrator` (and their user
IDs); unticking the custom `is_employee` field on an Employee also
excludes that person everywhere.

## Access control (four tiers)

`permissions.py` + `setup.ensure_access_control()`:

1. **Employee** — own records only (minimal).
2. **Manager** (role `Employee Manager`, synced automatically to anyone
   with reports) — the full employee allowlist, filtered to their own
   account by default in cards/charts (never tree-aggregated; lists and
   doc access stay tree-scoped),
   extended to every
   descendant in the `reports_to` tree (`team_employees()`): view/check
   descendants' records, approve/reject their leave
   applications, manual-attendance requests and overtime decisions, and
   maintain their Employee Performance Records. Managers can never
   approve their own leave or manual-attendance requests.
3. **HR** (HR User / HR Manager) — all employee-domain records for every
   employee (including payroll runs and HR Settings for HR Manager), but
   no admin-level records: no User/Role/DocType/System Settings/Server
   Script management, Company is read-only, and Email Account / Biometric
   Device Commands are admin-only (`setup._restrict_hr_admin_access`, DS HR
   module profile hides non-HR modules).
4. **Admin** — System Manager (plus the named admin identities, kept on a
   DS Admin role profile so the role survives saves) — unrestricted.
   The biometric device users are row-unrestricted for sync only and hold
   no desk/admin DocPerms. The built-in Administrator account is kept
   enabled with its password managed by Frappe itself (`__Auth` hash,
   site standard reset on migrate when it no longer verifies) — unlike
   Frappe Cloud, where Administrator is hidden and cloud-managed.

Enforced via `permission_query_conditions` and `has_permission` for
Employee, Employee Checkin, Attendance, Leave Application, Salary Slip,
Overtime Request, and Manual Attendance CheckIn Request. Roster/shift
masters, Salary Component, Appraisal Cycle, Leave Type and Leave
Allocation are deliberately not employee-facing (balances show on the
home dashboard; the leave form picks a type via a small API). Employees only
see their own manual-attendance/overtime requests even when HR created the
record — controllers key on the request's `employee`, not the owner.
Managers get the `Employee Manager` role via the `DS Employee Manager`
Role Profile, synced by `setup.sync_manager_role_for_employee`; required
employee documents (incl. Offer Letter) are seeded as required types and
enforced on HR saves only when the HR Settings switch below is on
(`overrides.employee_hooks.validate_employee_documents`).

Self-service check-in creation is **disabled for users** — punches come
from the biometric device only. Employee/Manager roles cannot create
check-ins or attendance from web or app, and HR cannot create Attendance
records directly either (`setup._restrict_web_checkin_out`); HR *can*
enter manual punches (Employee Checkin) in the desk, with attendance
marked system-side from punches as for device punches. The HRMS
mobile-app check-in panel is display-only and its setting is forced off.
Employee corrections go through Manual Attendance requests. Mandatory
employee documents are likewise **off for now**: HR Settings >
"Enforce Mandatory Employee Documents" (default off) gates the check in
`overrides.employee_hooks` — flip it on to enforce again. Employees land
directly on Employee Analytics (bare `/desk` redirects there for employees/managers, `/` redirects there for employees, managers, and HR, and login lands there for every tier including admins) and only
see the HR self-service shells. Overtime is tracked in minutes with mandatory
Reason/HR Remarks and a duplicate check at submit
(`doctype/overtime_request/`); manual attendance requests enforce quota,
reject, and override rules (`doctype/manual_attendance_checkin_request/`).

## DocTypes

- `Biometric Device`, `Biometric Device Request`, `Biometric Device Command`,
  `Fingerprint Mapping`
- `Manual Attendance CheckIn Request` (Pending/Approved/Rejected/Cancelled)
- `Overtime Request` (minutes; `hr_decision`: Pending / Justified /
  Partially Justified / Not Justified; auto-created from OUT punches via
  `doc_events` on Employee Checkin)
- `Employee Performance Record`

## Biometric device sync

This app ships the DigitalSweep biometric protocol used by the ESP32/R307 device:

- 10 Server Scripts (8 API methods, 2 DocType events) shipped as fixtures in
  `ds_hrms_changes/fixtures/biometric_server_scripts.json`
- Web page: `fingerprint-registration`
- API methods are exposed with the short names the firmware calls
  (`biometric_heartbeat`, `biometric_get_command`, etc.) via
  `override_whitelisted_methods` in `hooks.py`.

On first migrate the app creates the role `Biometric Device API` and the
device user `biometric@digital-sweep.com` with the firmware API credentials.
Create a `Biometric Device` whose `api_user` is that user, then map
fingerprint slots through `Fingerprint Mapping`.

## HRMS frontend overlays

The small HRMS UI changes are shipped in this app, not as edits to a fork
of HRMS:

- `ds_hrms_changes/overrides/hrms_frontend/src/components/CheckInPanel.vue`
  — display-only punch summary on the home page (last punch + elapsed
  time today). The check-in/check-out action and its modal were removed:
  nobody checks in from the app (the HR Settings mobile check-in switch
  is also forced off in `setup._restrict_web_checkin_out`).
- `BottomTabs.vue`, `views/Home.vue`, `views/attendance/Dashboard.vue`,
  `views/expense_claim/Dashboard.vue` — hide the Expense tab/shortcuts and
  attendance/expense buttons.

`setup.py::apply_hrms_frontend_overrides` copies these files into a stock
HRMS frontend on every `migrate` and `build` (`after_migrate` +
`after_app_build`), so they survive an HRMS upgrade.

## Local development (ds.localhost)

Run the standard dev stack — **no custom proxy, no asset watchers**:

```bash
cd <bench>
./start-stack.sh   # Redis (13000/11000), Flask on 8000 with DEV_SERVER=true,
                   # Socket.IO on 9000, worker + scheduler
```

Key points (learned the hard way):

- `DEV_SERVER=true` makes boot report `window.dev_server = 1` so Socket.IO
  connects **directly to port 9000**. Without it, sockets fall back to the
  web port and 404/400. Watchers stay off so hashed island filenames never
  churn (stale hashed URLs are the #1 cause of "page has not been built").
- After any rebuild, re-alias historical island hashes to the current build
  (`alias_islands.py` in the bench root) and restart the web process so its
  in-memory `assets_json` client cache picks up new hashes; verify with
  `ALL_BOOT_ASSETS_200`.
- **Caution:** never put a `<style src="...css">` in a *shared* component
  that is imported by a page entry — Rollup hoists it into a phantom CSS
  chunk import (`dashboard-ui.css_vue_type_style_…js`) that 404s and breaks
  the island mount. Keep `dashboard-ui.css` imports in the page entries
  themselves.
- `webserver_host` is set to `http://127.0.0.1` in
  `sites/common_site_config.json` so the realtime server's internal auth
  fetch works (Node cannot resolve `*.localhost` names).

## Deployment

Single custom app repo (`version-16` → `main`) is the source of truth,
published to both GitHub accounts
(`Mohit-Panaliya/ds-hrms-changes`,
`MohitPanaliyaDigitalSweep/ds-hrms-changes`) and deployed to two
`hr.local` servers. Never hardcode PATs in files — pass them inline on
the command line only. Full per-server runbooks (SSH users, bench paths,
git remotes, restart order) live in
[`docs/deployment.md`](docs/deployment.md); the short version per server
is: fetch + reset to `main` as the bench owner, `bench --site hr.local migrate`,
`bench build --app ds_hrms_changes` (Node on PATH), restart web/workers as
root, **then** `bench --site hr.local clear-cache` (clearing before the
restart lets a still-running old worker repopulate the hooks cache with
the previous registry), and verify login + boot assets return 200.

Verify the built island import graph has no missing imports (a missing
chunk file surfaces in the browser as *"This page has not been built"*),
and that all boot assets return 200.

## Documentation

- [`docs/roles-and-access.md`](docs/roles-and-access.md) — the four user
  types, which roles/profiles the app creates vs. stock, permission
  matrix, and approval rules
- [`docs/pages-and-flows.md`](docs/pages-and-flows.md) — pages, APIs, and
  end-to-end flows (leave, manual attendance, overtime, salary slips,
  goals/KRA, org chart, documents, dark mode)
- [`docs/deployment.md`](docs/deployment.md) — local stack, both-server
  deployment runbooks, verification checklist, troubleshooting
- [`docs/rust-anything.md`](docs/rust-anything.md) — Rust port analysis status

## Rust port status (rust-anything)

Checked with `rust-anything analyze` (v6.1.0): 1 package, 22 units —
15 ready, 7 caution, 0 blocked. Only the pure-logic units
(`overrides/`, `permissions.py`, `manual_attendance_checkin_request/`,
`overtime_request/`) are port candidates; the Frappe-bound `api/` unit
(readiness 0) and the Vue pages stay in Python/JS. No Rust port has been
bridged yet — a first-unit port needs an explicit end-state decision
(replace / bindings / scaffold) before `bridge`. See `docs/rust-anything.md`.

## Contributing

This app uses `pre-commit` for code formatting and linting. Please install
pre-commit and enable it for this repository:

```bash
cd apps/ds_hrms_changes
pre-commit install
```

Pre-commit is configured to use the following tools for checking and
formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

## License

mit
