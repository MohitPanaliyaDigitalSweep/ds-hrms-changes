# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Hierarchy-aware access control for employee-related doctypes.

Four tiers, decided per user:

1. Admin      - Administrator, System Manager, biometric API users and the
                named admin identities (Developer, Girish Lakhani, ...):
                unrestricted.
2. HR         - HR Manager / HR User: every employee record.
3. Manager    - an Employee who has anyone reporting to them (directly or
                through other managers): own records plus every descendant.
4. Employee   - everyone else: their own records only.

The rules are enforced at the database level with Permission Query
Conditions (lists, reports, link fields) and per-document checks
(has_permission), so the same rule holds for the desk, the PWA APIs and
anything else that goes through Frappe permissions.
"""

import frappe

# Users/employees that always keep full access, regardless of hierarchy.
ADMIN_USER_IDS = {
	"administrator",
	"developer@digital-sweep.com",
	"girish.lakhani@digital-sweep.com",
	"biometric@digital-sweep.com",
	"esp32@digital-sweep.com",
}
ADMIN_EMPLOYEE_NAMES = {"Developer", "Girish Rameshbhai Lakhani", "Administrator"}
ADMIN_ROLES = {"System Manager", "Biometric Device API"}
HR_ROLES = {"HR Manager", "HR User"}

MANAGER_ROLE = "Employee Manager"


def _roles(user):
	return set(frappe.get_roles(user))


def is_unrestricted(user=None) -> bool:
	"""True for admin and HR: they see every employee record.

	Row-level only - DocType permissions still separate the tiers: HR roles
	carry no admin-level doctypes (see setup._restrict_hr_admin_access),
	while System Manager/admins keep full DocPerm access."""
	user = user or frappe.session.user
	if user in ("Administrator",):
		return True
	if user == "Guest":
		return False
	roles = _roles(user)
	if ADMIN_ROLES & roles or HR_ROLES & roles:
		return True
	if user.lower() in ADMIN_USER_IDS:
		return True
	employee = frappe.db.get_value("Employee", {"user_id": user}, "employee_name")
	return bool(employee and employee.strip() in ADMIN_EMPLOYEE_NAMES)


def is_manager(user=None) -> bool:
	return MANAGER_ROLE in _roles(user or frappe.session.user)


def employee_for_user(user=None) -> str | None:
	user = user or frappe.session.user
	key = f"ds_employee_for_user::{user}"
	if hasattr(frappe.local, key):
		return getattr(frappe.local, key)
	employee = (
		frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
		or frappe.db.get_value("Employee", {"user_id": user}, "name")
	)
	setattr(frappe.local, key, employee)
	return employee


def team_employees(employee: str) -> set[str]:
	"""The employee plus every descendant through the reports_to tree."""
	key = f"ds_team_employees::{employee}"
	if hasattr(frappe.local, key):
		return getattr(frappe.local, key)
	rows = frappe.get_all(
		"Employee",
		filters={"is_employee": ["!=", 0]} if frappe.get_meta("Employee").has_field("is_employee") else {},
		fields=["name", "reports_to"],
		limit_page_length=0,
	)
	children: dict[str, list[str]] = {}
	for row in rows:
		if row.reports_to:
			children.setdefault(row.reports_to, []).append(row.name)
	team: set[str] = set()
	stack = [employee]
	while stack:
		current = stack.pop()
		if current in team:
			continue
		team.add(current)
		stack.extend(children.get(current, []))
	setattr(frappe.local, key, team)
	return team


def allowed_employees(user=None):
	"""Employee names the user may access; None means unrestricted."""
	if is_unrestricted(user):
		return None
	employee = employee_for_user(user)
	if not employee:
		return set()
	return team_employees(employee)


def _condition(doctype: str, field: str, user=None) -> str:
	allowed = allowed_employees(user)
	if allowed is None:
		return ""
	if is_manager(user):
		# Managers default to their OWN account everywhere lists/cards are
		# computed; descendants are reached manually (analytics picker,
		# notification/doc links), where doc-level checks still allow the
		# full tree. Never a tree-wide aggregate by default.
		own = employee_for_user(user)
		allowed = {own} if own else set()
	if not allowed:
		return "1=0"
	names = ", ".join(frappe.db.escape(name) for name in sorted(allowed))
	return f"`tab{doctype}`.`{field}` IN ({names})"


# --- Permission Query Conditions (one per doctype, wired in hooks.py) ---

def employee_query(user=None):
	return _condition("Employee", "name", user)


def checkin_query(user=None):
	return _condition("Employee Checkin", "employee", user)


def attendance_query(user=None):
	return _condition("Attendance", "employee", user)


def leave_query(user=None):
	return _condition("Leave Application", "employee", user)


def salary_slip_query(user=None):
	"""Salary is own-only even for managers: descendants' slips are never
	listed for a manager (HR/admin remain unrestricted)."""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""
	own = employee_for_user(user)
	if not own:
		return "1=0"
	return f"`tabSalary Slip`.`employee` = {frappe.db.escape(own)}"


def salary_slip_has_permission(doc, user=None, permission_type=None, ptype=None):
	"""Doc-level twin of salary_slip_query (covers print/download too)."""
	if not doc.get("employee"):
		return True
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	return doc.employee == employee_for_user(user)


def overtime_query(user=None):
	return _condition("Overtime Request", "employee", user)


def manual_attendance_query(user=None):
	return _condition("Manual Attendance CheckIn Request", "employee", user)

def leave_allocation_query(user=None):
	return _condition("Leave Allocation", "employee", user)


def goal_query(user=None):
	return _condition("Goal", "employee", user)


def performance_record_query(user=None):
	return _condition("Employee Performance Record", "employee", user)


# --- Per-document checks ---

def user_query(user=None):
	"""Plain employees/managers only ever list their own User record.

	Doctype-level read for User is granted to every desk user through
	DocShare (your own user doc is shared to yourself on save), bypassing
	controller has_permission hooks - so list/search visibility has to be
	trimmed here at the query level. HR/admin keep the full list.
	"""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return ""
	return f"`tabUser`.name = {frappe.db.escape(user)}"


def user_has_permission(doc, user=None, permission_type=None, ptype=None):
	"""Employees/managers must not see the User list (or other users) at all.

	Stock Frappe's User has_permission hook returns True for every desk user
	(only shielding the Administrator record itself), which makes the full
	user list searchable/listable by plain employees despite them holding
	no User DocPerm. Deny here for non-HR/non-admin users - except their own
	record, which My Settings/profile pages need. HR/Admin keep stock
	behaviour (their own hooks still run after this one).
	"""
	user = user or frappe.session.user
	if is_unrestricted(user):
		return True
	name = doc.get("name") if doc else None
	return bool(name and name == user)


def employee_has_permission(doc, user=None, permission_type=None):
	if not doc.get("name"):
		return True
	allowed = allowed_employees(user)
	return True if allowed is None else doc.name in allowed


# Approvals that create a benefit (leave balance, attendance) must never be
# self-approved: managers may submit/cancel only their descendants' records.
SELF_APPROVAL_GUARDED_DOCTYPES = {"Leave Application", "Manual Attendance CheckIn Request"}


def _employee_doc_has_permission(doc, user=None, permission_type=None, ptype=None):
	if not doc.get("employee"):
		return True
	allowed = allowed_employees(user)
	if allowed is None:
		return True
	if doc.employee not in allowed:
		return False
	effective_type = permission_type or ptype
	if effective_type in ("submit", "cancel") and doc.doctype in SELF_APPROVAL_GUARDED_DOCTYPES:
		return doc.employee != employee_for_user(user)
	return True
