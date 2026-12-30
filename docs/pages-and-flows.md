# Pages, APIs, and flows

## Pages

All dashboard pages are Frappe UI islands sharing
`ds_hrms_changes/page/dashboard-ui.css` (`dsd-*` classes) plus per-page
scoped styles. The shared stylesheet is imported only by page entries —
never by a shared component (a `<style src>` import in a shared component
produces a phantom CSS chunk that breaks the island mount).

| Page | URL | Roles | Purpose |
| --- | --- | --- | --- |
| Employee Analytics | `/desk/performance/employee-analytics` | Employee, ESS, Manager, HR, System Manager | Every employee's home (default landing); per-employee year/month analytics |
| All Employees Dashboard | `/desk/all-employees-dashboard` | HR User, HR Manager, System Manager | **HR/admin only.** Company-wide daily/overall/employee-level analytics |
| Employee Track Record | `/desk/daily-attendance-dashboard` | HR User, HR Manager, System Manager | **HR/admin only.** Single-employee day/week/month view; also embedded as a popup in All Employees |
| Organizational Chart | `/desk/organizational-chart` | HR, Employee, ESS, Manager (System Users) | Company directory chart (stock HRMS page, access widened by setup) |
| Biometric Sync | `/desk/biometric-sync` | System Manager | Device test & sync tools |

### All Employees Dashboard (HR/admin)

Three tabs driven by one universal header date filter (Today shortcut,
steppers, anchored calendar popover; carried in `?date=`):

- **Today's Analytics** (default): daily statistics in four uniform
  groups, status-mix donut beside the next-7-days leave list, pending
  manual/leave/overtime request cards with live counts, and the live
  timeline chart (fixed-size rows on a 920px-minimum scrollable canvas —
  widths never stretch/shrink with the data; horizontally scrollable on
  mobile).
- **Overall Analytics:** overall statistics, department/designation
  donuts (click filters Employee Level), and the **Monthly Attendance
  Sheet** (Present green, Leave red, Comp Off yellow, Half Day blue).
  The sheet highlights the selected day **by default** (soft crosshair:
  row + column washes, stronger intersection cell, `Esc` clears,
  arrow keys move rows); changing the header date or sheet month
  re-defaults it (selected date → today → first day of month).
- **Employee Level Analytics:** search + department filter, profile
  cards; clicking a card opens the Track Record popup for the selected
  date. Department/designation donut clicks also land here filtered.

### Employee Track Record (HR/admin)

Shared `EmployeeTrackRecord.vue` (standalone page + popup, no iframe).
Header filters sit at the end of the bar: Back (preserves date +
department in the URL), anchored calendar date picker, Department,
Employee — all synced in `?date=&department=&employee=` params.

- **Overview:** profile/KPIs, Today's Timeline (paired IN/OUT pills),
  Weekly Timesheet (Table/Bars toggle), Monthly Overview calendar.
  **Weekly and Monthly dates are selectable**: clicking a week row/bar
  or a calendar day loads that day everywhere (timeline, KPIs, badges)
  and emits `date-change`, so the standalone page updates its URL and
  the All Employees popup updates the dashboard date.
- **Analytics:** full-year Monthly Trend (average worked hours bar chart).

### Employee Analytics (employee home)

Year/month calendar picker in the header; tabs:

- **Analytics Overview:** KPI groups with icon chips, Quick Links
  (Employee Check-Ins, Leave Applications, Salary Slips, Overtime
  Requests, Attendance, Goals, KRA, plus a *Request Manual Attendance*
  action — the duplicate list link for manual requests was removed),
  12 month calendars, leave-balance gauge, attendance/monthly charts.
- **Today's Overview:** own date filter (independent of year/month),
  paired-pill day timeline, detailed punches table.
- **Employee details:** contact/employment/family summary and document
  status (required types shown as tracking info; enforcement is the
  HR Settings switch described below).

## APIs (`ds_hrms_changes/api/`)

| Method | Access | Purpose |
| --- | --- | --- |
| `employee_dashboards.get_all_employees_dashboard(date, sheet_month_offset)` | HR/admin | Company day state, live punches, leave balances, monthly sheet, timeline events |
| `employee_dashboards.get_daily_dashboard(date)` | HR/admin | Single-date picture (standalone Track Record wrapper header data) |
| `employee_dashboards.get_employee_time_tracking(employee, date, week_offset, month_offset)` | HR/admin | Day/week/month + analytics series for one employee |
| `employee_dashboards.update_request_status(name, action)` | HR/admin, or manager for descendants | Approve (submit) / reject manual attendance requests; backs dashboard cards and the desk form buttons |
| `employee_drone_view.get_drone_view(employee, year, month)` | own/tree/HR | Employee Analytics payload (events, KPIs, leaves, quota, overtime, today) |
| `employee_drone_view.get_employee_day_timeline(employee, date)` | own/tree/HR | Detailed day timeline (sessions, worked/out minutes) |
| `employee_drone_view.get_employee_options()` / `get_years()` | scoped | Pickers (permission-filtered) |
| `manual_attendance.get_quota(employee, date)` | own/tree/HR | Remaining monthly manual-request chances |
| `leave_actions.set_leave_status(name, approve\|reject)` | leave approver, manager, or HR | Sets status then submits, so stock ledger/attendance logic runs |
| `leave_actions.get_leave_type_options(...)` | users who can create leave | Leave Type picker for the leave form (employees hold no Leave Type read) |
| `biometric.*` (+ short aliases via `override_whitelisted_methods`) | device user / System Manager | ESP32/R307 protocol: heartbeat, commands, fingerprint sync, log ingestion helpers |

Hard-coded exclusions in pickers/dashboards/APIs: `Developer`,
`Girish Rameshbhai Lakhani`, `Administrator`, and anyone with the custom
`is_employee` checkbox unticked.

## Core flows

### Check-in / check-out policy

Punches come from the biometric device only. Employee/Manager roles hold
read-only Employee Checkin/Attendance; HR may enter **manual punches**
(Employee Checkin create/write in desk) but cannot create Attendance or
Attendance Request records directly (`setup._restrict_web_checkin_out`).
Attendance is marked system-side from punches (shift processing), exactly
as for device punches. Working hours are the **sum of valid IN→OUT
sessions only** (Shift Types are pinned in setup to Strictly-by-Log-Type
+ Every Valid Pair): unpaired punches from a forgotten check-in/out
contribute zero, breaks between sessions are not counted, and the
per-shift absent/half-day thresholds decide the status. Already-submitted
Attendance is never recalculated by this change. On sites with HR Settings geolocation tracking on,
punches must carry latitude/longitude (devices send sentinel
`0.000001` coords; desk manual entries need real coords). The HRMS
mobile/PWA check-in panel is display-only and its setting
(`allow_employee_checkin_from_mobile_app`) is forced off.

### Manual attendance requests

Employee-created correction requests with a monthly quota (HR Settings
`manual_attendance_request_limit`, default 3; only submitted, non-overridden
requests consume quota). HR (or the employee's manager) approves by
submitting — `apply_to_attendance` writes/creates the Attendance record —
or rejects (docstatus 2 + Rejected). The `override_monthly_limit` exemption
is HR-only. Grace/late/early flags derive from the Shift Type.

### Leave

Employees create Leave Applications (drafts). The named leave approver,
the employee's manager, or HR approves/rejects via
`leave_actions.set_leave_status` (status set + submit, so balances,
ledger entries, and attendance run through the stock controller).
Self-approval is blocked. Balances on dashboards/home are computed by
`get_leave_allocation` (employee_drone_view), which replicates
`get_leave_details` math over QB helpers so it works without Leave
Type/Leave Allocation read access.

### Overtime

OUT punches past shift-end + threshold (HR Settings
`overtime_threshold_minutes`, overridable per Shift Type) auto-create a
draft Overtime Request (`doc_events` on Employee Checkin, minutes-based).
The employee fills **Reason**; HR or their manager sets the decision
(Justified / Partially Justified / Not Justified) + HR Remarks and
submits. Submission is unique per employee/date and triggers
`rebuild_performance`, which maintains the Employee Performance Record
and the overtime summary fields on Employee. Employees can never set
the decision on their own request.

### Salary slips

Everyone below HR reads/prints **only their own** slips (managers
included — descendants' salary is never visible to them); HR/admin see all
slips — Salary Slip DocPerm is read + print for employee tiers, rows
scoped by `permissions.py`. No create/write at any employee tier.

### Goals, KRA, performance records

Employees create their own Goals (tree-scoped reads for managers) and
may create KRA entries (KRA is a shared master with no employee field).
Managers maintain descendants' Employee Performance Records (read/write).

### Organization Chart

Stock HRMS page, opened to all System Users by setup: page roles include
Employee/ESS/Manager, HR Settings `show_org_chart_to_all_employees` is
forced on, and a Property Setter pins
`Employee.reports_to.ignore_user_permissions = 1` so a user's manager
never filters out as non-existent under own-only Employee permissions.
The backend (`hrms/hr/page/organizational_chart`) is directory-only by
design (name, designation, department, branch, company email — no
salary/personal data) and scopes non-HR users to their own company.

### Mandatory documents

Employee Document Types are seeded as required (Offer Letter, Aadhaar,
PAN, Passport, 10th/12th Marksheets, Degree Certificate), but enforcement
is gated by HR Settings **“Enforce Mandatory Employee Documents”**
(`ds_enforce_required_documents`, default **off**). While off, HR saves
are never blocked for missing attachments; flip the switch on to enforce
again — no code change needed.

### Dark mode

Frappe v16 themes via `[data-theme]` on `<html>`; desk islands sync that
attribute onto their shadow root, so `[data-theme="dark"]` selectors in
island CSS work. Lessons baked into the CSS: never rely on
`--surface-modal` (does not exist in v16 — use `--card-bg`), pair every
hardcoded surface with a theme variable (`--surface-gray-*`,
`--outline-gray-*`, `--ink-gray-*`), and give tinted status/selection
surfaces explicit dark overrides (alpha overlays + light text). The
All Employees **timeline** track stripes use `--tl-cell`/`--tl-grid`
variables switched under `[data-theme="dark"]`.
