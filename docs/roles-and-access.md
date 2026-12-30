# Roles and access control

`ds_hrms_changes` implements four human tiers plus a non-human device
identity. Enforcement lives in `ds_hrms_changes/permissions.py` (row-level),
`ds_hrms_changes/setup.py` (`ensure_access_control` and helpers, applied on
every migrate), and `ds_hrms_changes/hooks.py` (hook registration).

## The four user types

| Tier | Who | Sees | Lands on |
| --- | --- | --- | --- |
| **Employee** | Everyone with an Employee record and no reports | Own records only | Employee Analytics (`/desk/performance/employee-analytics`); bare `/desk` redirects there |
| **Manager** | Employee who has descendants in the `reports_to` tree | Own account by default; descendants manually via picker/doc links (doc-level tree access); approves descendant requests | Employee Analytics (same as employee) |
| **HR** | `HR User` / `HR Manager` | All employee-domain records for everyone; no admin-level records | Normal desk |
| **Admin** | `System Manager`, built-in `Administrator`, named admins | Everything | Normal desk |

Plus machine identities: the biometric device users (`biometric@…`,
`esp32@…`) carry the `Biometric Device API` role. They are row-unrestricted
for sync (fingerprint/Employee lookups) but hold no desk/admin DocPerms.

## Roles: created vs. stock

**Created by this app** (in `setup.py`):

| Object | Purpose |
| --- | --- |
| Role `Employee Manager` (`desk_access=1`, home = Employee Analytics) | The manager tier marker; granted the approval DocPerms below |
| Role `Biometric Device API` | ESP32 firmware identity (`ensure_biometric_user`) |
| Role Profile `DS Employee Manager` → `Employee`, `Employee Manager` | Delivers the manager role durably — Frappe rebuilds roles from Role Profiles on every User save, so a directly appended role would be stripped |
| Role Profile `DS Admin` → `System Manager`, `Leave Approver`, `Expense Approver` | Keeps named admins (e.g. Girish) truly System Manager across saves, preserving their approver roles |
| Module Profile `DS Employee` | Blocks every module except Performance, Leaves, Payroll, Shift and Attendance, Private |
| Module Profile `DS HR` | Blocks everything except the HR-visible modules (adds HR Setup, Data, HR, Recruitment, Expenses, Tax and Benefits, Tenure, Projects, DS HRMS Changes) |

**Stock Frappe/HRMS roles we configure but do not create:**
`Employee`, `Employee Self Service`, `HR User`, `HR Manager`,
`System Manager`, `Leave Approver`, `Expense Approver`. `All`/`Guest` are
implicit, and `Desk User` is the implicit System-User role (disabled as a
DocPerm role in v16 — granted by user type, not by row assignment).

Role assignment mechanics:

- **Employee Manager** is synced from the `reports_to` tree
  (`_sync_manager_role_for`): on Employee insert/update (self + current and
  previous manager), and for every linked employee on migrate. Promotion
  adds the `DS Employee Manager` Role Profile; demotion removes it.
- **Module Profiles** are synced the same way (`DS Employee` for plain
  employees/managers, `DS HR` for pure-HR users, none for admins).
- HR/admin users are never put on employee profiles; device users
  (`biometric@…`, `esp32@…`) are excluded from admin-profile granting so
  the firmware identity stays API-limited.

## Employee allowlist (DocPerm level)

For `Employee`, `Employee Self Service`, and `Employee Manager` the app
maintains exact Custom DocPerm rows and **zeroes everything else**
(`_revoke_unlisted_employee_perms`): any stock grant outside the allowlist
is revoked on every migrate, so upgrades cannot silently widen access.

Allowed: Employee (read), Employee Checkin (read), Attendance (read),
Leave Application (read/write/create; manager also submit/cancel),
Salary Slip (read + print — own-slip download), Manual Attendance
CheckIn Request (read/write/create; manager also submit/cancel),
Overtime Request (read/write; manager also submit/cancel), Goal
(read/write/create), KRA (read/write/create), File (read/write/create),
Employee Performance Record (manager only: read/write), and read-only
masters the forms link to (Holiday List, Company, Department,
Designation, Branch, Employment Type, Gender, Employee Document Type).

Deliberately **not** employee-facing: Shift Type and roster doctypes
(Shift Schedule, Shift Schedule Assignment, Shift Assignment), Leave
Allocation, Leave Type, Salary Component, Appraisal Cycle. Leave
balances are computed for dashboards without these reads (see
`docs/pages-and-flows.md`), and the leave form picks a type through
`api.leave_actions.get_leave_type_options` (gated on leave-create
permission) instead of a direct Leave Type list.

## Row-level rules (`permissions.py`)

`allowed_employees(user)` returns `None` (unrestricted: HR/admin/device)
or the employee's `reports_to` tree (self + all descendants) for
doc-level/API checks. List query conditions (`_condition`) use that tree
for managers, so lists/doc access include descendants; **cards and
charts however default to the manager's own account** (the chart/card
wrappers in `api/chart_patch.py` inject an own-employee filter for
manager sessions), and descendants are reached manually (analytics
picker, direct doc links). It backs
`permission_query_conditions` and `has_permission` for Employee,
Employee Checkin, Attendance, Leave Application, Leave Allocation,
Salary Slip, Overtime Request, Manual Attendance CheckIn Request, Goal,
and Employee Performance Record — so the same rule holds in desk lists,
reports, link fields, and the PWA APIs. Plain employees therefore only
ever see their own rows; managers see their tree in lists/doc access
but own-account-only in card/chart aggregates; HR sees everyone.

Extra guards:

- **Self-approval blocked:** managers (and everyone non-HR) cannot
  submit/cancel their *own* Leave Application or Manual Attendance
  request (`_employee_doc_has_permission`), on top of the explicit
  checks in the leave/manual/overtime controllers and APIs.
- **User directory locked down:** plain employees/managers get an
  own-only User query condition (`user_query`) plus a doc-level deny
  (`user_has_permission`) — the doctype-level read Frappe grants via the
  self-shared User doc no longer exposes the user list to search.
- **Apps screen:** `extend_bootinfo` (`_restrict_apps_screen`) hides every
  non-HRMS app (ERPNext tile included) and non-HRMS dock entries for
  employee/manager sessions.
- **Landing:** Role `home_page` + `role_home_page` hook + DRONE_HOME
  constant send Employee/ESS/Manager logins to Employee Analytics; a
  `before_request` hook redirects bare `/desk`, `/desk/`, and `/desk/home` there for employees/managers, and redirects root `/` there for employees, managers, and HR (admins keep the desk home). (It raises a Werkzeug 302 `HTTPException`
  response — raising `frappe.Redirect` in `init_request` renders a
  bodiless 301 error page instead.)
- **Administrator account:** kept enabled as a System User with its
  password managed by Frappe itself (`__Auth` hash via
  `frappe.utils.password.update_password`, reset to the site standard
  `admin` on migrate only when the stored hash no longer verifies).
  Unlike Frappe Cloud, where Administrator is hidden and cloud-managed,
  self-hosted sites own this credential. Note the reset-on-migrate
  behaviour before changing it manually.

## Approval matrix

| Action | Employee | Manager | HR | Admin |
| --- | --- | --- | --- | --- |
| Create leave (own) | ✅ | ✅ | ✅ | ✅ |
| Approve/reject leave | — | ✅ descendants | ✅ all | ✅ |
| Create manual attendance request (own, quota) | ✅ | ✅ | ✅ | ✅ |
| Approve/reject manual request | — | ✅ descendants, never own | ✅ all | ✅ |
| Overtime: fill Reason | ✅ own | ✅ own | ✅ | ✅ |
| Overtime: set decision + submit | — | ✅ descendants, never own | ✅ all | ✅ |
| Enter manual punch (Employee Checkin, desk) | — | — | ✅ | ✅ |
| Create Attendance / Attendance Request directly | — | — | — | ✅ |
| Salary slips: view + download (print) | own only | **own only** (never descendants') | all | all |
| Goals / KRA | own goals, KRA list | tree goals | all | all |
| Employee Performance Records | — | read/write tree | full | full |
| All Employees Dashboard / Track Record | — | — | ✅ | ✅ |
| Organization Chart | ✅ company directory | ✅ | ✅ | ✅ |
| User list / admin doctypes | own record only | own only | read-only context* | ✅ |

\* HR can read User records needed for assignment pickers but holds no
User/Role/DocType/System Settings/Server Script DocPerms (see below).

## HR boundary (`_restrict_hr_admin_access`, `_mirror_hr_stock_perms`)

Stock HR DocPerms are first mirrored into Custom DocPerms (once any
custom row exists for a doctype, stock rows for *all* roles are ignored —
mirroring preserves HR’s intended grants), then admin-level doctypes are
cut down: `Email Account` and `Biometric Device Command` zeroed for HR
roles; `Company` and `Role` read-only. HR keeps the whole employee
domain (employees, attendance records, leave, payroll incl. Payroll
Entry for HR Manager, performance, recruitment, HR Settings write for
HR Manager). Web check-in creation is revoked for HR on Attendance and
Attendance Request (`_restrict_web_checkin_out`) — HR enters *punches*,
attendance is marked system-side from punches.
