# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Setup helpers for DS HRMS Changes.

All customisation of core HRMS/ERPNext doctypes is done through Custom Fields,
not by editing upstream DocType JSON, so HRMS can be upgraded independently.
"""

import shutil
from pathlib import Path

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.utils import cint

DASHBOARD_LABELS = {
	"Employee Analytics",
	"Employee Drone View",
	"Employee Track Record",
	"Daily Attendance Dashboard",
	"All Employees Dashboard",
}


def get_custom_fields() -> dict:
	return {
		"HR Settings": [
			{
				"fieldname": "manual_attendance_request_limit",
				"fieldtype": "Int",
				"insert_after": "attendance_settings_section",
				"label": "Monthly Manual Attendance CheckIn Request Limit",
				"default": "3",
				"non_negative": 1,
				"description": "HR can override the limit on individual requests.",
			},
			{
				"fieldname": "ds_enforce_required_documents",
				"fieldtype": "Check",
				"insert_after": "overtime_threshold_minutes",
				"label": "Enforce Mandatory Employee Documents",
				"default": "0",
				"description": "Off (for now): HR can save employees without the required documents attached. Turn on to make the documents flagged required mandatory again.",
			},
		{
				"fieldname": "overtime_threshold_minutes",
				"fieldtype": "Int",
				"insert_after": "manual_attendance_request_limit",
				"label": "Overtime Threshold (Minutes)",
				"default": "15",
				"non_negative": 1,
				"description": "Global default; can be overridden per Shift Type.",
			},
		],
		"Shift Type": [
			{
				"fieldname": "overtime_threshold_minutes",
				"fieldtype": "Int",
				"insert_after": "overtime_type",
				"label": "Overtime Threshold (Minutes)",
				"default": "0",
				"non_negative": 1,
				"description": "Leave 0 to use the HR Settings default.",
			},
		],
		"Employee": [
			{
				"fieldname": "is_employee",
				"fieldtype": "Check",
				"insert_after": "employee_name",
				"label": "Is Employee",
				"default": "1",
				"description": "Untick to exclude this person from all dashboards and reports.",
			},
			{
				"fieldname": "ds_family_background_section",
				"fieldtype": "Section Break",
				"insert_after": "health_details",
				"label": "Family Background Details",
			},
			{
				"fieldname": "father_name",
				"fieldtype": "Data",
				"insert_after": "ds_family_background_section",
				"label": "Father Name",
			},
			{
				"fieldname": "mother_name",
				"fieldtype": "Data",
				"insert_after": "father_name",
				"label": "Mother Name",
			},
			{
				"fieldname": "ds_family_column_break",
				"fieldtype": "Column Break",
				"insert_after": "mother_name",
			},
			{
				"fieldname": "father_occupation",
				"fieldtype": "Data",
				"insert_after": "ds_family_column_break",
				"label": "Father Occupation",
			},
			{
				"fieldname": "mother_occupation",
				"fieldtype": "Data",
				"insert_after": "father_occupation",
				"label": "Mother Occupation",
			},
			{
				"fieldname": "ds_family_column_break_2",
				"fieldtype": "Column Break",
				"insert_after": "mother_occupation",
			},
			{
				"fieldname": "spouse_name",
				"fieldtype": "Data",
				"insert_after": "ds_family_column_break_2",
				"label": "Spouse Name",
			},
			{
				"fieldname": "number_of_children",
				"fieldtype": "Int",
				"insert_after": "spouse_name",
				"label": "Number of Children",
			},
			{
				"fieldname": "ds_family_column_break_3",
				"fieldtype": "Column Break",
				"insert_after": "number_of_children",
			},
			{
				"fieldname": "spouse_date_of_birth",
				"fieldtype": "Date",
				"insert_after": "ds_family_column_break_3",
				"label": "Spouse Date of Birth",
			},
			{
				"fieldname": "marriage_anniversary_date",
				"fieldtype": "Date",
				"insert_after": "spouse_date_of_birth",
				"label": "Marriage Anniversary Date",
			},
			{
				"fieldname": "overtime_performance_section",
				"fieldtype": "Section Break",
				"insert_after": "status",
				"label": "Overtime Performance",
			},
			{
				"fieldname": "overtime_justified_minutes",
				"fieldtype": "Int",
				"insert_after": "overtime_performance_section",
				"label": "Justified Overtime Minutes",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_partially_justified_minutes",
				"fieldtype": "Int",
				"insert_after": "overtime_justified_minutes",
				"label": "Partially Justified Overtime Minutes",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_not_justified_minutes",
				"fieldtype": "Int",
				"insert_after": "overtime_partially_justified_minutes",
				"label": "Not Justified Overtime Minutes",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_requests_count",
				"fieldtype": "Int",
				"insert_after": "overtime_not_justified_minutes",
				"label": "Overtime Requests",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_performance_score",
				"fieldtype": "Float",
				"insert_after": "overtime_requests_count",
				"label": "Overtime Performance Score",
				"read_only": 1,
			},
		],
	}


EMPLOYEE_DOCUMENT_TYPES = [
	("Offer Letter", 0, 0, "Signed offer letter issued to the employee at hiring."),
	("Aadhaar Card", 1, 0, "Government identity card - attach a clear copy (front/back)."),
	("PAN Card", 1, 0, "Permanent Account Number card issued by the Income Tax Department."),
	("Passport", 1, 1, "Passport copy; expiry date is tracked for renewal alerts."),
	("10th Marksheet", 0, 0, "Secondary School (Class 10) marksheet."),
	("12th Marksheet", 0, 0, "Higher Secondary (Class 12) marksheet."),
	("Degree Certificate", 0, 0, "Graduation / post-graduation degree certificate."),
]


def ensure_employee_document_types():
	"""Create the mandatory Employee Document Types if they do not exist yet.

	Stock HRMS ships the Employee Document Type master and the Documents
	child table on Employee; this app only seeds the required types. HR can
	add more types (flagged required or optional) from the master list.
	"""
	if not frappe.db.exists("DocType", "Employee Document Type"):
		return
	for name, has_number, has_expiry, description in EMPLOYEE_DOCUMENT_TYPES:
		if frappe.db.exists("Employee Document Type", name):
			continue
		frappe.get_doc(
			{
				"doctype": "Employee Document Type",
				"document_type": name,
				"is_required": 1,
				"has_number": has_number,
				"has_expiry": has_expiry,
				"description": description,
			}
		).insert(ignore_permissions=True)


# --- Four access tiers (see ds_hrms_changes/permissions.py) ---

# The complete employee self-service allowlist. Anything a role holds outside
# this map is revoked by _revoke_unlisted_employee_perms below, so new stock
# permissions cannot silently widen employee access on upgrade.
#
# Punches and attendance are records only: Employee Checkin and Attendance
# are read-only (no create/write from web or app - punches come from the
# biometric device, corrections go through Manual Attendance requests).
# Salary Slip is read + print so employees can download their own slips;
# row access is own-only for every non-HR tier (managers included) per
# permissions.py salary_slip_query / salary_slip_has_permission.
EMPLOYEE_DOC_PERMS = {
	"Employee": {"read": 1},
	"Employee Checkin": {"read": 1},
	"Attendance": {"read": 1},
	"Leave Application": {"read": 1, "write": 1, "create": 1},
	"Salary Slip": {"read": 1, "print": 1},
	"Manual Attendance CheckIn Request": {"read": 1, "write": 1, "create": 1},
	"Overtime Request": {"read": 1, "write": 1},
	"Goal": {"read": 1, "write": 1, "create": 1},
	"KRA": {"read": 1, "write": 1, "create": 1},
	"File": {"read": 1, "write": 1, "create": 1},
	# Read-only masters the allowed forms link to. Deliberately NOT here:
	# Shift Type / roster (Shift Schedule, Shift Assignment), Leave Type,
	# Leave Allocation, Salary Component and Appraisal Cycle - employees
	# never manage these (leave balance is shown on their home dashboard;
	# the leave form picks a type via api.leave_actions instead).
	"Holiday List": {"read": 1},
	"Company": {"read": 1},
	"Department": {"read": 1},
	"Designation": {"read": 1},
	"Branch": {"read": 1},
	"Employment Type": {"read": 1},
	"Gender": {"read": 1},
	"Employee Document Type": {"read": 1},
}
# Managers (second user type): everything an employee can do, plus checking
# descendants' records and approving their leave, manual-attendance and
# overtime requests. Row access to descendants is enforced by
# permissions.py; self-approval stays blocked there and in the controllers.
MANAGER_EXTRA_PERMS = {
	"Leave Application": {"read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1},
	"Manual Attendance CheckIn Request": {"read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1},
	"Overtime Request": {"read": 1, "write": 1, "submit": 1, "cancel": 1},
	"Employee Performance Record": {"read": 1, "write": 1},
}
# Leave Application.status is permlevel 1: without level-1 write the field
# is "masked" on save and silently restored from the DB (approvals revert).
MANAGER_PERMLEVEL1_PERMS = {"Leave Application": {"read": 1, "write": 1}}
EMPLOYEE_ROLES = ("Employee", "Employee Self Service")
DRONE_HOME = "/desk/performance/employee-analytics"


PERM_FLAGS = (
	"read",
	"write",
	"create",
	"submit",
	"cancel",
	"delete",
	"amend",
	"export",
	"print",
	"email",
	"report",
	"share",
	"import",
)


def _ensure_custom_docperm(doctype, role, flags, permlevel=0):
	"""One canonical Custom DocPerm row per (doctype, role).

	Custom DocPerm rows override the stock permissions for that role, so the
	row must carry the exact intended flags - earlier rows for these roles are
	replaced, otherwise a leftover create/write would survive.
	"""
	desired = {flag: 0 for flag in PERM_FLAGS}
	desired.update(flags)
	desired["if_owner"] = flags.get("if_owner", 0)

	rows = frappe.get_all(
		"Custom DocPerm",
		filters={"parent": doctype, "role": role, "permlevel": permlevel},
		pluck="name",
	)
	if len(rows) == 1:
		doc = frappe.get_doc("Custom DocPerm", rows[0])
		changed = False
		for key, value in desired.items():
			if doc.get(key) != value:
				doc.set(key, value)
				changed = True
		if changed:
			doc.save(ignore_permissions=True)
		return
	for name in rows:
		frappe.delete_doc("Custom DocPerm", name, ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "Custom DocPerm",
			"parent": doctype,
			"parenttype": "DocType",
			"parentfield": "permissions",
			"role": role,
			"permlevel": permlevel,
			**desired,
		}
	).insert(ignore_permissions=True)


def _revoke_unlisted_employee_perms(role, allowed):
	"""Zero every permission `role` holds outside the employee allowlist.

	Stock HRMS/Frappe grant the Employee role write/create access to many
	doctypes (Attendance, Attendance Request, Expense Claim, ...). A Custom
	DocPerm row overrides the stock row for that role, so an all-zero row at
	each permlevel the role appears at revokes it completely.
	"""
	parents: dict[str, set[int]] = {}
	for source in ("DocPerm", "Custom DocPerm"):
		for row in frappe.get_all(
			source, filters={"role": role}, fields=["parent", "permlevel"], limit_page_length=0
		):
			parents.setdefault(row.parent, set()).add(row.permlevel or 0)
	for doctype, levels in parents.items():
		if doctype in allowed or not frappe.db.exists("DocType", doctype):
			continue
		for permlevel in levels:
			_ensure_custom_docperm(doctype, role, {}, permlevel=permlevel)


def _add_role(user, role):
	if not frappe.db.exists("User", user) or user == "Administrator":
		return
	if frappe.db.exists("Has Role", {"parent": user, "parenttype": "User", "role": role}):
		return
	doc = frappe.get_doc("User", user)
	doc.append("roles", {"role": role})
	doc.save(ignore_permissions=True)


def _remove_role(user, role):
	if not frappe.db.exists("User", user) or not frappe.db.exists("Has Role", {"parent": user, "parenttype": "User", "role": role}):
		return
	doc = frappe.get_doc("User", user)
	doc.roles = [row for row in doc.roles if row.role != role]
	doc.save(ignore_permissions=True)


DS_MANAGER_ROLE_PROFILE = "DS Employee Manager"


def _ensure_manager_role_profile():
	"""Role Profile carrying Employee + Employee Manager.

	User.validate rebuilds roles from Role Profiles on every save
	(populate_role_profile_roles), so a directly appended Employee Manager
	role is stripped again immediately. Managers therefore carry this
	profile instead; non-managers only have the stock Employee profile.
	"""
	from ds_hrms_changes.permissions import MANAGER_ROLE

	if not frappe.db.exists("DocType", "Role Profile"):
		return
	roles = ["Employee", MANAGER_ROLE]
	if frappe.db.exists("Role Profile", DS_MANAGER_ROLE_PROFILE):
		doc = frappe.get_doc("Role Profile", DS_MANAGER_ROLE_PROFILE)
		if {row.role for row in (doc.get("roles") or [])} != set(roles):
			doc.set("roles", [])
			for role in roles:
				doc.append("roles", {"role": role})
			doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": "Role Profile",
				"role_profile": DS_MANAGER_ROLE_PROFILE,
				"roles": [{"role": role} for role in roles],
			}
		).insert(ignore_permissions=True)


def _sync_employee_user_permissions(employee_name):
	"""Mirror the Employee User Permissions with the reports_to tree.

	User Permission conditions AND with our permission query conditions in
	list queries, so a manager whose row only names themself would still
	see only their own records in lists. Plain employees get exactly their
	tree (just themself when they have no reports).
	"""
	if not employee_name or not frappe.db.exists("DocType", "User Permission"):
		return
	user = frappe.db.get_value("Employee", employee_name, "user_id")
	if not user or not _is_plain_employee_user(user):
		return
	from ds_hrms_changes.permissions import team_employees

	desired = team_employees(employee_name)
	existing = {
		row.for_value: row.name
		for row in frappe.get_all(
			"User Permission",
			filters={"user": user, "allow": "Employee"},
			fields=["name", "for_value"],
			limit_page_length=0,
		)
	}
	for employee in sorted(desired - set(existing)):
		frappe.get_doc(
			{"doctype": "User Permission", "user": user, "allow": "Employee", "for_value": employee}
		).insert(ignore_permissions=True)
	for employee, name in existing.items():
		if employee not in desired:
			frappe.delete_doc("User Permission", name, ignore_permissions=True)


def _sync_manager_role_for(employee_name):
	"""Add/remove the Employee Manager role for one employee's user."""
	from ds_hrms_changes.permissions import ADMIN_USER_IDS, MANAGER_ROLE

	if not employee_name:
		return
	user = frappe.db.get_value("Employee", employee_name, "user_id")
	if not user or user in ("Administrator", "Guest") or user.lower() in ADMIN_USER_IDS:
		return
	_sync_employee_blocked_modules(user)
	_sync_hr_module_profile(user)
	has_reports = bool(frappe.db.exists("Employee", {"reports_to": employee_name}))
	doc = frappe.get_doc("User", user)
	profiles = {row.role_profile for row in (doc.get("role_profiles") or [])}
	if not profiles:
		# No role profiles: populate_role_profile_roles is inactive, so
		# maintain the role row directly.
		if has_reports:
			_add_role(user, MANAGER_ROLE)
		else:
			_remove_role(user, MANAGER_ROLE)
		_sync_employee_user_permissions(employee_name)
		return
	if has_reports and DS_MANAGER_ROLE_PROFILE not in profiles:
		_ensure_manager_role_profile()
		doc.append("role_profiles", {"role_profile": DS_MANAGER_ROLE_PROFILE})
		doc.save(ignore_permissions=True)
	elif not has_reports and DS_MANAGER_ROLE_PROFILE in profiles:
		doc.role_profiles = [
			row for row in doc.role_profiles if row.role_profile != DS_MANAGER_ROLE_PROFILE
		]
		doc.save(ignore_permissions=True)
	_sync_employee_user_permissions(employee_name)


def sync_manager_role_for_employee(doc, method=None):
	"""Give the Employee Manager role only to employees who have reports.

	Syncs the employee themself plus their current and previous manager, so
	assigning or removing a reports_to updates both sides immediately.
	"""
	targets = {doc.name, doc.get("reports_to")}
	before = doc.get_doc_before_save() if hasattr(doc, "get_doc_before_save") else None
	if before:
		targets.add(before.get("reports_to"))
	for employee_name in targets:
		_sync_manager_role_for(employee_name)


# Modules an employee's desk may show. Everything else is blocked per user
# (User.block_modules) so the desk is blank apart from their own HR records
# and the analytics homepage under Performance.
EMPLOYEE_VISIBLE_MODULES = {
	"Performance",
	"Leaves",
	"Payroll",
	"Shift and Attendance",
	"Private",
}


def _is_plain_employee_user(user) -> bool:
	if not user or user == "Administrator" or user == "Guest":
		return False
	from ds_hrms_changes.permissions import ADMIN_USER_IDS

	if user.lower() in ADMIN_USER_IDS:
		return False
	roles = set(frappe.get_roles(user))
	if roles & {"HR Manager", "HR User", "System Manager", "Biometric Device API"}:
		return False
	return bool(roles & set(EMPLOYEE_ROLES))


EMPLOYEE_MODULE_PROFILE = "DS Employee"


def _ensure_employee_module_profile():
	"""Module Profile blocking every module outside the employee allowlist.

	User.validate_allowed_modules overwrites block_modules from the user's
	Module Profile on save (the stock "Employee - HR" profile only blocks
	33 modules), so the profile - not the rows - is the thing to own.
	"""
	if not frappe.db.exists("DocType", "Module Profile"):
		return []
	blocked = sorted(
		row.name
		for row in frappe.get_all("Module Def", fields=["name"], limit_page_length=0)
		if row.name not in EMPLOYEE_VISIBLE_MODULES
	)
	previous = frappe.flags.in_install
	frappe.flags.in_install = True
	try:
		if frappe.db.exists("Module Profile", EMPLOYEE_MODULE_PROFILE):
			doc = frappe.get_doc("Module Profile", EMPLOYEE_MODULE_PROFILE)
			if {row.module for row in (doc.get("block_modules") or [])} != set(blocked):
				doc.set("block_modules", [])
				for module in blocked:
					doc.append("block_modules", {"module": module})
				doc.save(ignore_permissions=True)
		else:
			frappe.get_doc(
				{
					"doctype": "Module Profile",
					"module_profile_name": EMPLOYEE_MODULE_PROFILE,
					"block_modules": [{"module": module} for module in blocked],
				}
			).insert(ignore_permissions=True)
	finally:
		frappe.flags.in_install = previous
	return blocked


def _sync_employee_blocked_modules(user):
	"""Put one plain employee user on the DS Employee module profile."""
	if not _is_plain_employee_user(user):
		return
	blocked = _ensure_employee_module_profile()
	if not blocked:
		return
	doc = frappe.get_doc("User", user)
	if doc.module_profile == EMPLOYEE_MODULE_PROFILE and {
		row.module for row in (doc.get("block_modules") or [])
	} == set(blocked):
		return
	doc.module_profile = EMPLOYEE_MODULE_PROFILE
	doc.save(ignore_permissions=True)


# --- HR tier: every employee-domain record, no admin-level records ---

HR_ROLES_ALL = ("HR Manager", "HR User")

# Modules an HR user's desk may show (employee set + the HR domain).
HR_VISIBLE_MODULES = EMPLOYEE_VISIBLE_MODULES | {
	"DS HRMS Changes",
	"HR Setup",
	"Data",
	"HR",
	"Recruitment",
	"Expenses",
	"Tax and Benefits",
	"Tenure",
	"Projects",
}

# Admin/infra doctypes HR roles must not touch at all. A Custom DocPerm row
# overrides the stock row for the role; pure-HR users also simply have no
# write access to User/Role/DocType/System Settings/Server Script because
# no HR DocPerm row grants it (unlike System Manager).
HR_ZERO_PERMS_DOCTYPES = ("Email Account", "Biometric Device Command")
# Employee-domain linked masters HR may read but not administer.
HR_READONLY_DOCTYPES = {"Company": {"read": 1}, "Role": {"read": 1}}

DS_HR_MODULE_PROFILE = "DS HR"
DS_ADMIN_ROLE_PROFILE = "DS Admin"


def _mirror_hr_stock_perms():
	"""Copy stock HR DocPerm rows into Custom DocPerms, flags intact.

	Once any Custom DocPerm exists for a doctype, get_valid_perms drops the
	stock rows for every role - the employee sweep's zero rows would
	otherwise silently strip HR access wherever HR has no custom row yet
	(e.g. HR Settings). Mirroring preserves the stock intent; the admin
	restrictions below then override the few admin-level doctypes.
	"""
	fields = ["role", "parent", "permlevel", *PERM_FLAGS, "if_owner"]
	for row in frappe.get_all(
		"DocPerm",
		filters={"role": ["in", list(HR_ROLES_ALL)]},
		fields=fields,
		limit_page_length=0,
	):
		flags = {flag: int(row.get(flag) or 0) for flag in PERM_FLAGS if row.get(flag)}
		if row.get("if_owner"):
			flags["if_owner"] = 1
		_ensure_custom_docperm(row.parent, row.role, flags, permlevel=row.permlevel or 0)


def _restrict_hr_admin_access():
	"""Zero/read-only the admin-level doctypes on the HR roles."""
	for role in HR_ROLES_ALL:
		if not frappe.db.exists("Role", role):
			continue
		for doctype in HR_ZERO_PERMS_DOCTYPES:
			if not frappe.db.exists("DocType", doctype):
				continue
			levels = {
				row.permlevel or 0
				for source in ("DocPerm", "Custom DocPerm")
				for row in frappe.get_all(
					source,
					filters={"role": role, "parent": doctype},
					fields=["permlevel"],
					limit_page_length=0,
				)
			} or {0}
			for permlevel in levels:
				_ensure_custom_docperm(doctype, role, {}, permlevel=permlevel)
		for doctype, flags in HR_READONLY_DOCTYPES.items():
			if frappe.db.exists("DocType", doctype):
				_ensure_custom_docperm(doctype, role, flags)


def _ensure_hr_module_profile():
	"""Module Profile blocking everything outside the HR-visible modules."""
	if not frappe.db.exists("DocType", "Module Profile"):
		return []
	blocked = sorted(
		row.name
		for row in frappe.get_all("Module Def", fields=["name"], limit_page_length=0)
		if row.name not in HR_VISIBLE_MODULES
	)
	previous = frappe.flags.in_install
	frappe.flags.in_install = True
	try:
		if frappe.db.exists("Module Profile", DS_HR_MODULE_PROFILE):
			doc = frappe.get_doc("Module Profile", DS_HR_MODULE_PROFILE)
			if {row.module for row in (doc.get("block_modules") or [])} != set(blocked):
				doc.set("block_modules", [])
				for module in blocked:
					doc.append("block_modules", {"module": module})
				doc.save(ignore_permissions=True)
		else:
			frappe.get_doc(
				{
					"doctype": "Module Profile",
					"module_profile_name": DS_HR_MODULE_PROFILE,
					"block_modules": [{"module": module} for module in blocked],
				}
			).insert(ignore_permissions=True)
	finally:
		frappe.flags.in_install = previous
	return blocked


def _sync_hr_module_profile(user):
	"""Put pure-HR users (no System Manager) on the DS HR module profile."""
	from ds_hrms_changes.permissions import ADMIN_USER_IDS

	if not user or user in ("Administrator", "Guest"):
		return
	current = frappe.db.get_value("User", user, "module_profile")
	roles = set(frappe.get_roles(user))
	is_admin = bool(roles & {"System Manager"}) or user.lower() in ADMIN_USER_IDS
	is_hr = bool(roles & set(HR_ROLES_ALL))
	if is_admin or not is_hr:
		if current == DS_HR_MODULE_PROFILE:
			doc = frappe.get_doc("User", user)
			doc.module_profile = ""
			doc.save(ignore_permissions=True)
		return
	if not _ensure_hr_module_profile():
		return
	if current != DS_HR_MODULE_PROFILE:
		doc = frappe.get_doc("User", user)
		doc.module_profile = DS_HR_MODULE_PROFILE
		doc.save(ignore_permissions=True)


def _ensure_administrator_account():
	"""Keep the built-in Administrator enabled with a Frappe-managed password.

	On Frappe Cloud the Administrator login is hidden/lapsed and its
	password is cloud-managed; on this self-hosted site Frappe itself owns
	it. The account stays enabled (Frappe also forbids disabling standard
	users) and its password hash lives in Frappe's __Auth table, reset to
	the site standard when it no longer verifies.
	"""
	if not frappe.db.exists("User", "Administrator"):
		return
	doc = frappe.get_doc("User", "Administrator")
	changed = False
	if not doc.enabled:
		doc.enabled = 1
		changed = True
	if doc.user_type != "System User":
		doc.user_type = "System User"
		changed = True
	if changed:
		doc.save(ignore_permissions=True)
	from frappe.utils.password import check_password, update_password

	try:
		check_password("Administrator", "admin")
	except Exception:
		update_password("Administrator", "admin")


def _ensure_admin_users():
	"""Named admin identities really carry System Manager (full access).

	Like the manager role, a directly appended role is stripped on save by
	populate_role_profile_roles, so admins carry the DS Admin Role Profile.
	Device users (biometric/esp32) are excluded - they stay API-limited.
	"""
	from ds_hrms_changes.permissions import ADMIN_USER_IDS, MANAGER_ROLE

	device_users = {"biometric@digital-sweep.com", "esp32@digital-sweep.com"}
	if not frappe.db.exists("DocType", "Role Profile"):
		return
	admin_roles = ["System Manager", "Leave Approver", "Expense Approver"]
	if frappe.db.exists("Role Profile", DS_ADMIN_ROLE_PROFILE):
		doc = frappe.get_doc("Role Profile", DS_ADMIN_ROLE_PROFILE)
		if {row.role for row in (doc.get("roles") or [])} != set(admin_roles):
			doc.set("roles", [])
			for role in admin_roles:
				doc.append("roles", {"role": role})
			doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": "Role Profile",
				"role_profile": DS_ADMIN_ROLE_PROFILE,
				"roles": [{"role": role} for role in admin_roles],
			}
		).insert(ignore_permissions=True)
	for user in sorted(ADMIN_USER_IDS):
		if user in device_users or user == "administrator" or not frappe.db.exists("User", user):
			continue
		if "System Manager" in frappe.get_roles(user):
			continue
		doc = frappe.get_doc("User", user)
		profiles = {row.role_profile for row in (doc.get("role_profiles") or [])}
		if DS_ADMIN_ROLE_PROFILE not in profiles:
			doc.append("role_profiles", {"role_profile": DS_ADMIN_ROLE_PROFILE})
			doc.save(ignore_permissions=True)


WEB_CHECKIN_DOCTYPES = ("Employee Checkin", "Attendance", "Attendance Request")
WEB_CHECKIN_WRITE_FLAGS = ("create", "write", "submit", "cancel", "delete", "amend")


def _restrict_web_checkin_out():
	"""No self-service check-in/check-out creation from web or app.

	Employee and Manager keep read/report access to punch and attendance
	records only. HR may additionally enter manual punches (Employee
	Checkin create/write) in the desk - attendance is still marked
	system-side from punches, and direct Attendance/Attendance Request
	creation stays off for HR too. Corrections for employees go through
	Manual Attendance requests. The biometric device API role and admin
	(System Manager) are untouched.
	"""
	from ds_hrms_changes.permissions import MANAGER_ROLE

	targets = [(role, WEB_CHECKIN_DOCTYPES) for role in (*EMPLOYEE_ROLES, MANAGER_ROLE)]
	targets += [(role, ("Attendance", "Attendance Request")) for role in HR_ROLES_ALL]
	for role, doctypes in targets:
		if not frappe.db.exists("Role", role):
			continue
		for doctype in doctypes:
			if not frappe.db.exists("DocType", doctype):
				continue
			row = None
			for source in ("Custom DocPerm", "DocPerm"):
				rows = frappe.get_all(
					source,
					filters={"parent": doctype, "role": role, "permlevel": 0},
					fields=[*PERM_FLAGS, "if_owner"],
					limit_page_length=1,
				)
				if rows:
					row = rows[0]
					break
			if not row:
				continue
			flags = {
				flag: int(row.get(flag) or 0)
				for flag in PERM_FLAGS
				if row.get(flag) and flag not in WEB_CHECKIN_WRITE_FLAGS
			}
			if row.get("if_owner"):
				flags["if_owner"] = 1
			_ensure_custom_docperm(doctype, role, flags)
	# The HRMS mobile/PWA check-in panel keys off this stock setting.
	if frappe.get_meta("HR Settings").has_field("allow_employee_checkin_from_mobile_app"):
		if cint(frappe.db.get_single_value("HR Settings", "allow_employee_checkin_from_mobile_app")):
			frappe.db.set_single_value("HR Settings", "allow_employee_checkin_from_mobile_app", 0)


def employee_landing_path(user=None):
	"""Employee Analytics landing for employee/manager users.

	HR and admin users keep the normal desk home; website-only and
	unlinked users are unaffected.
	"""
	user = user or frappe.session.user
	if not user or user in ("Administrator", "Guest"):
		return None
	from ds_hrms_changes.permissions import ADMIN_USER_IDS

	if user.lower() in ADMIN_USER_IDS:
		return None
	roles = set(frappe.get_roles(user))
	if roles & {"HR Manager", "HR User", "System Manager"}:
		return None
	if roles & {"Employee", "Employee Self Service", "Employee Manager"}:
		return DRONE_HOME
	return None


def home_landing_path(user=None):
	"""Root `/` landing: Employee Analytics for employee/manager/HR
	system users. Admins (System Manager / named admins / Administrator)
	keep the normal desk home; guests and website users are unaffected.
	"""
	user = user or frappe.session.user
	if not user or user in ("Administrator", "Guest"):
		return None
	from ds_hrms_changes.permissions import ADMIN_USER_IDS

	if user.lower() in ADMIN_USER_IDS:
		return None
	if frappe.get_cached_value("User", user, "user_type") != "System User":
		return None
	roles = set(frappe.get_roles(user))
	if roles & {"Employee", "Employee Self Service", "Employee Manager", "HR User", "HR Manager", "System Manager"}:
		return DRONE_HOME
	return None


def login_landing_path(user=None):
	"""Login homepage for every system-user tier (incl. System Manager)."""
	user = user or frappe.session.user
	if not user or user == "Guest":
		return None
	if frappe.get_cached_value("User", user, "user_type") != "System User":
		return None
	roles = set(frappe.get_roles(user))
	if roles & {"Employee", "Employee Self Service", "Employee Manager", "HR User", "HR Manager", "System Manager"}:
		return DRONE_HOME
	return None


def redirect_employee_desk_home():
	"""Homepages for every tier, enforced in before_request (which runs
	after LoginManager has populated the login response):

	- POST /api/method/login: landing page is Employee Analytics for
	  employee/manager/HR/System Manager system users (pure System
	  Manager users would otherwise land on app/hr via their default
	  workspace, which set_user_info resolves after on_login hooks).
	- `/`: same landing for employee/manager/HR system users.
	- bare /desk: employees/managers only (HR/admins keep the desk).
	"""
	request = getattr(frappe, "request", None)
	path = getattr(request, "path", "") if request else ""
	if path == "/api/method/login":
		response = getattr(frappe.local, "response", None)
		if response and response.get("message") == "Logged In" and login_landing_path():
			response["home_page"] = "desk/performance/employee-analytics"
		return
	if path == "/":
		target = home_landing_path()
	elif path in ("/desk", "/desk/", "/desk/home"):
		target = employee_landing_path()
	else:
		return
	if target:
		# frappe.Redirect raised here (init_request) would land in the generic
		# exception handler as a bodiless 301 error page; Werkzeug's Redirect
		# is an HTTPException and renders a proper Location response.
		from werkzeug.exceptions import HTTPException
		from werkzeug.wrappers import Response

		raise HTTPException(response=Response(status=302, headers={"Location": target}))


def _restrict_apps_screen(bootinfo):
	"""Employees/managers only ever see the HRMS app.

	ERPNext (and Framework) still declare apps-screen entries with
	on_apps_screen=True even when every module of theirs is blocked for
	the user, so the desktop tile shows up alongside HRMS. Mirror the
	has_permission=False shape get_app_data uses for inaccessible apps:
	entry kept for labelling, but off the apps screen with no dock/routes.
	"""
	if not employee_landing_path():
		return
	for app in (bootinfo.get("app_data") or []):
		if app.get("app_name") in ("hrms", "ds_hrms_changes"):
			continue
		app["on_apps_screen"] = False
		app["dock"] = []
		app["app_route"] = ""
		app["desk_route"] = ""
	dock = bootinfo.get("dock") or {}
	bootinfo["dock"] = {name: entries for name, entries in dock.items() if name == "hrms"}


# Employee-facing Number Cards / Dashboard Charts for the dock-item
# workspaces (Leaves, Payroll, Performance, Shift & Attendance). Card and
# chart queries run through frappe.get_list, so permission query
# conditions scope them per user automatically (own rows for employees,
# tree for managers, everyone for HR) - labels stay neutral for that reason.
EMPLOYEE_NUMBER_CARDS = [
	{"label": "Open Leave Applications", "document_type": "Leave Application", "function": "Count",
	 "filters_json": '[["Leave Application", "docstatus", "=", 0], ["Leave Application", "status", "=", "Open"]]',
	 "module": "Leaves", "color": "#2563eb"},
	{"label": "Approved Leave Days", "document_type": "Leave Application", "function": "Sum",
	 "aggregate_function_based_on": "total_leave_days",
	 "filters_json": '[["Leave Application", "docstatus", "=", 1], ["Leave Application", "status", "=", "Approved"]]',
	 "module": "Leaves", "color": "#10b981"},
	{"label": "Salary Slips", "document_type": "Salary Slip", "function": "Count",
	 "filters_json": '[["Salary Slip", "docstatus", "=", 1]]',
	 "module": "Payroll", "color": "#7c3aed"},
	{"label": "Total Net Salary", "document_type": "Salary Slip", "function": "Sum", "currency": "INR",
	 "aggregate_function_based_on": "net_pay",
	 "filters_json": '[["Salary Slip", "docstatus", "=", 1]]',
	 "module": "Payroll", "color": "#059669"},
	{"label": "Open Overtime Requests", "document_type": "Overtime Request", "function": "Count",
	 "filters_json": '[["Overtime Request", "docstatus", "=", 0], ["Overtime Request", "hr_decision", "=", "Pending"]]',
	 "module": "Performance", "color": "#f59e0b"},
	{"label": "Justified Overtime Minutes", "document_type": "Overtime Request", "function": "Sum",
	 "aggregate_function_based_on": "overtime_minutes",
	 "filters_json": '[["Overtime Request", "docstatus", "=", 1], ["Overtime Request", "hr_decision", "=", "Justified"]]',
	 "module": "Performance", "color": "#8b5cf6"},
	{"label": "Pending Manual Requests", "document_type": "Manual Attendance CheckIn Request", "function": "Count",
	 "filters_json": '[["Manual Attendance CheckIn Request", "docstatus", "=", 0], ["Manual Attendance CheckIn Request", "status", "=", "Pending"]]',
	 "module": "Shift and Attendance", "color": "#b45309"},
	{"label": "Check-ins This Month", "document_type": "Employee Checkin", "function": "Count",
	 "filters_json": '[["Employee Checkin", "time", "Timespan", "this month"]]',
	 "module": "Shift and Attendance", "color": "#0ea5e9"},
]

EMPLOYEE_DASHBOARD_CHARTS = [
	{"label": "Goals by Status", "chart_type": "Group By", "document_type": "Goal",
	 "group_by_type": "Count", "group_by_based_on": "status", "module": "Performance"},
	{"label": "Leave Applications by Month", "chart_type": "Count", "document_type": "Leave Application",
	 "based_on": "from_date", "time_interval": "Monthly", "timespan": "Last Year",
	 "filters_json": '[["Leave Application", "docstatus", "=", 1]]', "module": "Leaves"},
]

# Workspace content layouts (what the dock-item home pages actually
# render): employee cards/charts first, working stock widgets kept,
# onboarding blocks dropped. (type, doc name, column width)
EMPLOYEE_WORKSPACE_CONTENT = {
	"Leaves": [
		("number_card", "Open Leave Applications", 4),
		("number_card", "Approved Leave Days", 4),
		("number_card", "Number of Employees on Leave (Today)", 4),
		("number_card", "Holidays in this month", 4),
		("chart", "Leave Applications by Type", 12),
		("chart", "Leave Applications by Month", 12),
	],
	"Payroll": [
		("number_card", "Salary Slips", 4),
		("number_card", "Total Net Salary", 4),
		("number_card", "Total Outgoing Salary(Last month)", 4),
		("chart", "Outgoing Salary", 12),
	],
	"Performance": [
		("number_card", "Open Overtime Requests", 4),
		("number_card", "Justified Overtime Minutes", 4),
		("number_card", "Goals In Progress", 4),
		("chart", "Goals by Status", 12),
	],
	"Shift & Attendance": [
		("number_card", "Pending Manual Requests", 4),
		("number_card", "Check-ins This Month", 4),
		("number_card", "Total Present (This Month)", 4),
		("number_card", "Total Absent (This Month)", 4),
		("number_card", "Late Entry (This Month)", 4),
	],
}

# Stock Report-type charts that error for employees (no report permission):
# removed from the workspaces; Document-type replacements above cover them.
EMPLOYEE_WORKSPACE_REMOVE_CHARTS = {
	"Shift & Attendance": ["Attendance Count", "Attendance by Status", "Attendance by Month"],
	"Performance": ["Appraisal Overview"],
	"Payroll": ["Salary Slips by Month"],
}

# Charts retired from employee workspaces: delete the docs so they do
# not linger in search/lists.
EMPLOYEE_DASHBOARD_CHARTS_REMOVE = ["Salary Slips by Month", "Attendance by Status", "Attendance by Month"]

# Workspace -> (number card labels, chart labels), attached first so the
# employee-relevant widgets lead each dock item's home page.
EMPLOYEE_WORKSPACE_WIDGETS = {
	"Leaves": (["Open Leave Applications", "Approved Leave Days"], ["Leave Applications by Month"]),
	"Payroll": (["Salary Slips", "Total Net Salary"], []),
	"Performance": (["Open Overtime Requests", "Justified Overtime Minutes"], ["Goals by Status"]),
	"Shift & Attendance": (["Pending Manual Requests", "Check-ins This Month"], []),
}


def _ensure_employee_workspace_cards():
	"""Create the employee Number Cards/Charts and pin them to the top of
	their dock-item workspaces, so every employee homepage shows related
	data instead of blank/error widgets."""
	if frappe.db.exists("DocType", "Number Card"):
		for spec in EMPLOYEE_NUMBER_CARDS:
			# Plain numbers unless the card is money: blank currency (no ₹
			# formatting) and no "% since yesterday" percentage stats.
			currency = spec.get("currency") or ""
			if not frappe.db.exists("Number Card", spec["label"]):
				frappe.get_doc(
					{
						"doctype": "Number Card",
						"label": spec["label"],
						"type": "Document Type",
						"document_type": spec["document_type"],
						"function": spec["function"],
						"aggregate_function_based_on": spec.get("aggregate_function_based_on") or "",
						"filters_json": spec.get("filters_json") or "[]",
						"module": spec["module"],
						"is_public": 1,
						"color": spec.get("color") or "",
						"currency": currency,
						"show_percentage_stats": 0,
						"stats_time_interval": "",
					}
				).insert(ignore_permissions=True)
			else:
				doc = frappe.get_doc("Number Card", spec["label"])
				changed = False
				if (doc.get("currency") or "") != currency:
					doc.currency = currency
					changed = True
				if cint(doc.get("show_percentage_stats")):
					doc.show_percentage_stats = 0
					changed = True
				if changed:
					doc.save(ignore_permissions=True)
	if frappe.db.exists("DocType", "Dashboard Chart"):
		for chart_name in EMPLOYEE_DASHBOARD_CHARTS_REMOVE:
			if frappe.db.exists("Dashboard Chart", chart_name):
				try:
					frappe.db.delete("Dashboard Chart Link", {"chart": chart_name})
					frappe.db.delete("Workspace Chart", {"chart_name": chart_name})
					frappe.delete_doc("Dashboard Chart", chart_name, ignore_permissions=True)
				except Exception:
					try:
						frappe.db.delete("Dashboard Chart", {"name": chart_name})
					except Exception:
						pass
		for spec in EMPLOYEE_DASHBOARD_CHARTS:
			if frappe.db.exists("Dashboard Chart", spec["label"]):
				# Count/group charts are never amounts: clear any currency
				# (and any stale sync stamp; the API wrapper keeps it clear).
				doc = frappe.get_doc("Dashboard Chart", spec["label"])
				changed = False
				if doc.get("currency"):
					doc.currency = ""
					changed = True
				if doc.get("last_synced_on"):
					doc.last_synced_on = None
					changed = True
				if changed:
					doc.save(ignore_permissions=True)
				continue
			if not frappe.db.exists("Dashboard Chart", spec["label"]):
				values = {
					"doctype": "Dashboard Chart",
					"chart_name": spec["label"],
					"label": spec["label"],
					"chart_type": spec["chart_type"],
					"document_type": spec["document_type"],
					"module": spec["module"],
					"is_public": 1,
				}
				for key in ("based_on", "group_by_type", "group_by_based_on", "time_interval", "timespan"):
					if spec.get(key):
						values[key] = spec[key]
				values["filters_json"] = spec.get("filters_json") or "[]"
				frappe.get_doc(values).insert(ignore_permissions=True)

	if not frappe.db.exists("DocType", "Workspace"):
		return
	for workspace_name, (card_labels, chart_labels) in EMPLOYEE_WORKSPACE_WIDGETS.items():
		if not frappe.db.exists("Workspace", workspace_name):
			continue
		workspace = frappe.get_doc("Workspace", workspace_name)
		changed = False
		for labels, fieldname, link_field in (
			(card_labels, "number_cards", "number_card_name"),
			(chart_labels, "charts", "chart_name"),
		):
			if not workspace.meta.has_field(fieldname):
				continue
			remove = EMPLOYEE_WORKSPACE_REMOVE_CHARTS.get(workspace_name, []) if fieldname == "charts" else []
			existing = [row.get(link_field) for row in (workspace.get(fieldname) or [])]
			new_labels = [label for label in labels if label not in existing]
			if not new_labels and not (remove and any(name in existing for name in remove)):
				continue
			rows = [
				{link_field: row.get(link_field), "label": row.get("label")}
				for row in (workspace.get(fieldname) or [])
				if row.get(link_field) not in remove
			]
			workspace.set(fieldname, [])
			for label in new_labels:
				workspace.append(fieldname, {link_field: label, "label": label})
			for row in rows:
				workspace.append(fieldname, row)
			changed = True
		desired_content = EMPLOYEE_WORKSPACE_CONTENT.get(workspace_name)
		if desired_content and workspace.meta.has_field("content"):
			import json
			import secrets

			try:
				existing_blocks = json.loads(workspace.content or "[]")
			except Exception:
				existing_blocks = []
			if not isinstance(existing_blocks, list):
				existing_blocks = []
			name_field = {"chart": "chart_name", "number_card": "number_card_name"}
			by_key = {}
			for blk in existing_blocks:
				if isinstance(blk, dict) and blk.get("type") in name_field:
					data = blk.get("data") or {}
					by_key[(blk["type"], data.get(name_field[blk["type"]]))] = blk
			final_blocks = []
			for btype, bname, col in desired_content:
				key = (btype, bname)
				if key in by_key:
					blk = dict(by_key[key])
					blk["data"] = dict(blk.get("data") or {})
					blk["data"]["col"] = col
				else:
					blk = {"id": secrets.token_hex(5), "type": btype, "data": {name_field[btype]: bname, "col": col}}
				final_blocks.append(blk)
			if final_blocks != existing_blocks:
				workspace.content = json.dumps(final_blocks)
				changed = True
		if changed:
			workspace.save(ignore_permissions=True)


def _ensure_strict_session_working_hours():
	"""Working hours = sum of valid IN->OUT sessions only, on every shift.

	All Shift Types are pinned to Strictly-by-Log-Type pairing with Every
	Valid Pair calculation: unpaired punches (forgotten check-in/out)
	contribute zero time, breaks between sessions are not counted, and
	the existing per-shift absent/half-day thresholds decide the status.
	Already-submitted Attendance is never recalculated by this.
	"""
	if not frappe.db.exists("DocType", "Shift Type"):
		return
	meta = frappe.get_meta("Shift Type")
	updates = {}
	if meta.has_field("determine_check_in_and_check_out"):
		updates["determine_check_in_and_check_out"] = "Strictly based on Log Type in Employee Checkin"
	if meta.has_field("working_hours_calculation_based_on"):
		updates["working_hours_calculation_based_on"] = "Every Valid Check-in and Check-out"
	if not updates:
		return
	for name in frappe.get_all("Shift Type", pluck="name", limit_page_length=0):
		current = frappe.db.get_value("Shift Type", name, list(updates), as_dict=True) or {}
		diff = {k: v for k, v in updates.items() if current.get(k) != v}
		if diff:
			frappe.db.set_value("Shift Type", name, diff)
	# Production sites run with geolocation tracking on (device punches
	# always carry coords); pin it so reinstalls keep the validation.
	if frappe.get_meta("HR Settings").has_field("allow_geolocation_tracking"):
		if not cint(frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking")):
			frappe.db.set_single_value("HR Settings", "allow_geolocation_tracking", 1)


def _restrict_reports_for_employees():
	"""Employees get no stock reports: drop their roles from every Report.

	Report rows are also gated by the ref-doctype report permission, but
	listing them in an employee sidebar only leads to permission errors.
	"""
	from ds_hrms_changes.permissions import MANAGER_ROLE

	roles = (*EMPLOYEE_ROLES, MANAGER_ROLE)
	placeholders = ", ".join(["%s"] * len(roles))
	frappe.db.sql(
		f"DELETE FROM `tabHas Role` WHERE parenttype = 'Report' AND role IN ({placeholders})",
		roles,
	)
	# A Dashboard Chart sharing a Report's name lends it the chart's roles in
	# the sidebar's unfiltered Has Role lookup; drop the same roles there too.
	frappe.db.sql(
		f"""DELETE FROM `tabHas Role` WHERE parenttype = 'Dashboard Chart'
		AND role IN ({placeholders}) AND parent IN (SELECT name FROM `tabReport`)""",
		roles,
	)


def ensure_access_control():
	"""Create the manager role, minimal DocPerms, landing page and role sync."""
	from ds_hrms_changes.permissions import MANAGER_ROLE

	if not frappe.db.exists("Role", MANAGER_ROLE):
		frappe.get_doc(
			{"doctype": "Role", "role_name": MANAGER_ROLE, "desk_access": 1}
		).insert(ignore_permissions=True)

	for role in (*EMPLOYEE_ROLES, MANAGER_ROLE):
		if not frappe.db.exists("Role", role):
			continue
		perms = dict(EMPLOYEE_DOC_PERMS)
		if role == MANAGER_ROLE:
			perms.update(MANAGER_EXTRA_PERMS)
		for doctype, flags in perms.items():
			if frappe.db.exists("DocType", doctype):
				_ensure_custom_docperm(doctype, role, flags)
		if role == MANAGER_ROLE:
			for doctype, flags in MANAGER_PERMLEVEL1_PERMS.items():
				if frappe.db.exists("DocType", doctype):
					_ensure_custom_docperm(doctype, role, flags, permlevel=1)
		_revoke_unlisted_employee_perms(role, set(perms))

	_ensure_hr_module_profile()
	_mirror_hr_stock_perms()
	_restrict_hr_admin_access()
	_restrict_web_checkin_out()
	_ensure_strict_session_working_hours()
	_restrict_reports_for_employees()
	for role in HR_ROLES_ALL:
		for user in frappe.get_all(
			"Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent"
		):
			_sync_hr_module_profile(user)
	_ensure_admin_users()
	_ensure_administrator_account()
	for role in EMPLOYEE_ROLES:
		for user in frappe.get_all(
			"Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent"
		):
			_sync_employee_blocked_modules(user)

	# One landing place for every employee (and HR): the Drone View page.
	for role in (*EMPLOYEE_ROLES, MANAGER_ROLE, *HR_ROLES_ALL):
		if frappe.db.exists("Role", role):
			frappe.db.set_value("Role", role, "home_page", DRONE_HOME)
	# All Employees Dashboard + Employee Track Record are HR/admin tools
	# only (managers still action descendant requests from desk forms).
	for page_name in ("daily-attendance-dashboard", "all-employees-dashboard"):
		if frappe.db.exists("Page", page_name):
			page = frappe.get_doc("Page", page_name)
			kept = [
				row for row in (page.get("roles") or [])
				if row.role not in (*EMPLOYEE_ROLES, MANAGER_ROLE)
			]
			if len(kept) != len(page.get("roles") or []):
				page.roles = kept
				page.save(ignore_permissions=True)

	# Organization Chart: every user may open it (directory fields only,
	# company-scoped for non-HR by the chart's own check_access), and the
	# reports_to link must ignore user permissions so a user's manager
	# never renders as non-existent under own-only Employee permissions.
	if frappe.db.exists("DocType", "Property Setter"):
		setter = frappe.db.get_value(
			"Property Setter",
			{"doc_type": "Employee", "field_name": "reports_to", "property": "ignore_user_permissions"},
			["name", "value"],
			as_dict=True,
		)
		if setter and str(setter.value) not in ("1", "True"):
			frappe.db.set_value("Property Setter", setter.name, "value", "1")
		elif not setter:
			frappe.get_doc(
				{
					"doctype": "Property Setter",
					"doctype_or_field": "DocField",
					"doc_type": "Employee",
					"field_name": "reports_to",
					"property": "ignore_user_permissions",
					"property_type": "Check",
					"value": "1",
				}
			).insert(ignore_permissions=True)
	if frappe.db.exists("Page", "organizational-chart"):
		page = frappe.get_doc("Page", "organizational-chart")
		existing = {row.role for row in (page.get("roles") or [])}
		changed = False
		for role in (*EMPLOYEE_ROLES, MANAGER_ROLE):
			if role not in existing and frappe.db.exists("Role", role):
				page.append("roles", {"role": role})
				changed = True
		if changed:
			page.save(ignore_permissions=True)
	if frappe.get_meta("HR Settings").has_field("show_org_chart_to_all_employees"):
		if not cint(frappe.db.get_single_value("HR Settings", "show_org_chart_to_all_employees")):
			frappe.db.set_single_value("HR Settings", "show_org_chart_to_all_employees", 1)

	if frappe.db.exists("Page", "employee-analytics"):
		page = frappe.get_doc("Page", "employee-analytics")
		existing = {row.role for row in (page.get("roles") or [])}
		changed = False
		for role in (*EMPLOYEE_ROLES, MANAGER_ROLE):
			if role not in existing and frappe.db.exists("Role", role):
				page.append("roles", {"role": role})
				changed = True
		if changed:
			page.save(ignore_permissions=True)

	_ensure_employee_workspace_cards()

	# Keep the manager role/profile in sync with the reports_to tree.
	_ensure_manager_role_profile()
	for employee in frappe.get_all(
		"Employee", filters={"user_id": ["is", "set"]}, pluck="name", limit_page_length=0
	):
		_sync_manager_role_for(employee)


def _ensure_employee_field_order():
	"""Pin Employee form layout: our custom fields at their designed
	positions in the field_order Property Setter (ERPNext's setter, created
	at install, predates our fields and drops them to the end). Regenerated
	idempotently from the current order minus our fields, reinserted after
	their anchors - matches the layout tuned on the production site."""
	if not frappe.db.exists("DocType", "Employee"):
		return
	blocks = [
		("employee_name", ["is_employee"]),
		(
			"status",
			[
				"overtime_performance_section",
				"overtime_justified_minutes",
				"overtime_partially_justified_minutes",
				"overtime_not_justified_minutes",
				"overtime_requests_count",
				"overtime_performance_score",
			],
		),
		(
			"health_details",
			[
				"ds_family_background_section",
				"father_name",
				"mother_name",
				"ds_family_column_break",
				"father_occupation",
				"mother_occupation",
				"ds_family_column_break_2",
				"spouse_name",
				"number_of_children",
				"ds_family_column_break_3",
				"spouse_date_of_birth",
				"marriage_anniversary_date",
			],
		),
	]
	import json

	meta = frappe.get_meta("Employee")
	meta_fields = [f.fieldname for f in meta.fields]
	ours = {f for _, fields in blocks for f in fields}
	setter = frappe.db.get_value(
		"Property Setter",
		{"doc_type": "Employee", "property": "field_order"},
		["name", "value"],
		as_dict=True,
	)
	order = []
	if setter and setter.value:
		try:
			order = [f for f in json.loads(setter.value) if f in meta_fields]
		except Exception:
			order = []
	if not order:
		order = list(meta_fields)
	order = [f for f in order if f not in ours]
	for f in meta_fields:
		if f not in order and f not in ours:
			order.append(f)
	for anchor, fields in blocks:
		fields = [f for f in fields if f in meta_fields]
		idx = order.index(anchor) + 1 if anchor in order else len(order)
		order[idx:idx] = fields
	new_value = json.dumps(order)
	if setter:
		if setter.value != new_value:
			frappe.db.set_value("Property Setter", setter.name, "value", new_value)
	else:
		frappe.get_doc(
			{
				"doctype": "Property Setter",
				"doctype_or_field": "DocType",
				"doc_type": "Employee",
				"property": "field_order",
				"property_type": "Data",
				"value": new_value,
			}
		).insert(ignore_permissions=True)


def create_ds_custom_fields():
	create_custom_fields(get_custom_fields(), ignore_validate=True)
	_ensure_employee_field_order()
	remove_old_overtime_hour_fields()
	rebuild_overtime_performance()


def remove_old_overtime_hour_fields():
	"""Drop the pre-minutes Employee custom fields (hours -> minutes rename)."""
	for fieldname in (
		"overtime_justified_hours",
		"overtime_partially_justified_hours",
		"overtime_not_justified_hours",
	):
		name = frappe.db.get_value(
			"Custom Field", {"dt": "Employee", "fieldname": fieldname}
		)
		if name:
			frappe.delete_doc("Custom Field", name, ignore_permissions=True)


def rebuild_overtime_performance():
	"""Recompute Employee/Performance minutes from the stored request minutes."""
	if not frappe.db.exists("DocType", "Overtime Request"):
		return
	from ds_hrms_changes.ds_hrms_changes.doctype.overtime_request.overtime_request import (
		rebuild_performance,
	)

	months = frappe.db.sql(
		"""SELECT DISTINCT employee, YEAR(`date`) AS y, MONTH(`date`) AS m
		FROM `tabOvertime Request` WHERE docstatus = 1""",
		as_dict=True,
	)
	for row in months:
		rebuild_performance(row.employee, int(row.y), int(row.m))


def _add_sidebar_item(doc, after_label, item):
	is_section = item.get("type") == "Section Break"

	def matches(row):
		if row.label != item.get("label"):
			return False
		if is_section:
			return row.type == "Section Break"
		return (
			row.type == "Link"
			and row.link_type == item.get("link_type")
			and row.link_to == item.get("link_to")
		)

	existing = next((row for row in doc.items if matches(row)), None)
	if existing:
		if item.get("icon") and existing.icon != item["icon"]:
			existing.icon = item["icon"]
			return True
		return False
	row = doc.append("items", item)
	doc.items.remove(row)
	position = next(
		(i + 1 for i, existing in enumerate(doc.items) if existing.label == after_label), None
	)
	if position is None:
		doc.items.append(row)
	else:
		doc.items.insert(position, row)
	for index, existing in enumerate(doc.items):
		existing.idx = index + 1
	return True


def _deduplicate_sidebar(doc, keep_link_types):
	"""Drop repeated section breaks and redundant dashboard links."""
	seen_sections = set()
	rows = []
	for row in doc.items:
		if row.type == "Section Break":
			if row.label in seen_sections:
				continue
			seen_sections.add(row.label)
		if row.type == "Link" and row.label in DASHBOARD_LABELS:
			if row.link_type not in keep_link_types:
				continue
			key = (row.link_type, row.link_to)
			if key in [(r.link_type, r.link_to) for r in rows if r.type == "Link"]:
				continue
		rows.append(row)
	if len(rows) != len(doc.items):
		doc.items = rows
		for index, row in enumerate(rows):
			row.idx = index + 1
		return True
	return False


def add_sidebar_links():
	"""Keep the custom doctypes and dashboards visible in the HR sidebar."""
	if not frappe.db.exists("Sidebar", "Shift & Attendance"):
		return
	attendance = frappe.get_doc("Sidebar", "Shift & Attendance")
	changed = _add_sidebar_item(
		attendance,
		"Attendance Request",
		{
			"type": "Link",
			"link_type": "DocType",
			"link_to": "Manual Attendance CheckIn Request",
			"label": "Manual Attendance CheckIn Request",
			"icon": "calendar-check",
		},
	)
	changed |= _add_sidebar_item(
		attendance,
		"Overtime Slip",
		{
			"type": "Link",
			"link_type": "DocType",
			"link_to": "Overtime Request",
			"label": "Overtime Request",
			"icon": "clock",
		},
	)
	if changed:
		attendance.save(ignore_permissions=True)

	if not frappe.db.exists("Sidebar", "Performance"):
		return
	performance = frappe.get_doc("Sidebar", "Performance")
	# The analytics page was renamed: keep one row, relabel it and drop the
	# duplicates. Written straight to the DB because an app-owned sidebar
	# cannot be saved outside developer mode.
	rows = [
		r
		for r in performance.items
		if r.type == "Link" and r.link_to in ("employee-analytics", "employee-drone-view")
	]
	for row in rows:
		if row.link_to == "daily-attendance-dashboard" and row.label != "Employee Track Record":
			frappe.db.set_value("Sidebar Item", row.name, "label", "Employee Track Record", update_modified=False)
			row.label = "Employee Track Record"
	for index, row in enumerate(rows):
		if index == 0:
			if row.label != "Employee Analytics":
				frappe.db.set_value("Sidebar Item", row.name, "label", "Employee Analytics", update_modified=False)
			row.label = "Employee Analytics"
			if row.link_to != "employee-analytics":
				frappe.db.set_value("Sidebar Item", row.name, "link_to", "employee-analytics", update_modified=False)
				row.link_to = "employee-analytics"
		else:
			frappe.db.delete("Sidebar Item", {"name": row.name})
			performance.items.remove(row)
	changed = False
	changed |= _add_sidebar_item(
		performance,
		"Employee Promotion",
		{
			"type": "Section Break",
			"link_type": "DocType",
			"label": "Employee Performance",
		},
	)
	changed |= _add_sidebar_item(
		performance,
		"Employee Performance",
		{
			"type": "Link",
			"link_type": "DocType",
			"link_to": "Employee Performance Record",
			"label": "Employee Performance Record",
			"icon": "trending-up",
		},
	)
	changed |= _add_sidebar_item(
		performance,
		"Employee Performance Record",
		{"type": "Section Break", "link_type": "DocType", "label": "Dashboards"},
	)
	for name, label, icon in (
		("employee-analytics", "Employee Analytics", "layout-dashboard"),
		("daily-attendance-dashboard", "Employee Track Record", "calendar-days"),
		("all-employees-dashboard", "All Employees Dashboard", "users"),
	):
		changed |= _add_sidebar_item(
			performance,
			"Dashboards",
			{"type": "Link", "link_type": "Page", "link_to": name, "label": label, "icon": icon},
		)
	# Earlier setups appended these rows on every migrate and kept both a Page
	# link and a Dashboard link for each dashboard. Keep one working link each.
	changed |= _deduplicate_sidebar(performance, keep_link_types={"Page"})
	if changed:
		performance.save(ignore_permissions=True)


DASHBOARD_WIDGETS = {
	"Employee Drone View": {
		"cards": ["Total Present (This Month)", "Total Absent (This Month)", "Late Entry (This Month)", "Early Exit (This Month)"],
		"charts": [("Attendance Count", "Full"), ("Check In", "Full")],
	},
	"Daily Attendance Dashboard": {
		"cards": ["Total Present (This Month)", "Total Absent (This Month)", "Late Entry (This Month)", "Early Exit (This Month)"],
		"charts": [("Attendance Count", "Full")],
	},
	"All Employees Dashboard": {
		"cards": ["Total Employees", "New Hires (This Year)"],
		"charts": [("Department Wise Employee Count", "Half"), ("Employees by Age", "Half")],
	},
}


def ensure_dashboard_native_widgets():
	"""Attach Frappe's own Number Cards and Dashboard Charts to the HR dashboards.

	The dashboards are standard documents, but their child-table links are not
	reliably synced from JSON on migrate, so they are ensured here. Missing
	Number Card / Dashboard Chart records are skipped rather than failing.
	"""
	for name, spec in DASHBOARD_WIDGETS.items():
		if not frappe.db.exists("Dashboard", name):
			frappe.get_doc(
				{"doctype": "Dashboard", "dashboard_name": name, "module": "DS HRMS Changes"}
			).insert(ignore_permissions=True, ignore_mandatory=True)
		existing_cards = set(
			frappe.get_all("Number Card Link", filters={"parent": name, "parenttype": "Dashboard"}, pluck="card")
		)
		for idx, card in enumerate(spec["cards"], 1):
			if card in existing_cards or not frappe.db.exists("Number Card", card):
				continue
			frappe.get_doc(
				{"doctype": "Number Card Link", "parent": name, "parenttype": "Dashboard",
				 "parentfield": "cards", "card": card, "idx": idx}
			).insert(ignore_permissions=True)
		existing_charts = set(
			frappe.get_all("Dashboard Chart Link", filters={"parent": name, "parenttype": "Dashboard"}, pluck="chart")
		)
		for idx, (chart, width) in enumerate(spec["charts"], 1):
			if chart in existing_charts or not frappe.db.exists("Dashboard Chart", chart):
				continue
			frappe.get_doc(
				{"doctype": "Dashboard Chart Link", "parent": name, "parenttype": "Dashboard",
				 "parentfield": "charts", "chart": chart, "width": width, "idx": idx}
			).insert(ignore_permissions=True)


def ensure_compact_page_type():
	"""The page JSON's type is not synced on migrate; set it so /desk/<page> mounts the island."""
	if frappe.db.exists("Page", "employee-analytics"):
		frappe.db.set_value("Page", "employee-analytics", "title", "Employee Analytics")
	if frappe.db.exists("Page", "daily-attendance-dashboard"):
		frappe.db.set_value("Page", "daily-attendance-dashboard", "title", "Employee Track Record")
	if frappe.db.exists("Sidebar", "Performance"):
		sidebar = frappe.get_doc("Sidebar", "Performance")
		renamed = False
		for row in sidebar.items:
			if row.link_to == "employee-analytics" and row.label != "Employee Analytics":
				row.label = "Employee Analytics"
				renamed = True
		if renamed:
			sidebar.save(ignore_permissions=True)
	for name in (
		"employee-analytics",
		"daily-attendance-dashboard",
		"all-employees-dashboard",
	):
		if not frappe.db.exists("Page", name):
			continue
		if frappe.db.get_value("Page", name, "type") != "Frappe UI":
			frappe.db.set_value("Page", name, "type", "Frappe UI")


def remove_retired_page_names():
	"""The analytics page moved from employee-drone-view to employee-analytics."""
	if frappe.db.exists("Page", "employee-drone-view"):
		frappe.delete_doc("Page", "employee-drone-view", ignore_permissions=True, force=True)


def remove_retired_compact_view():
	"""Compact View was merged into Drone View; drop its leftover records.

	Files are deleted in git, but Page/Dashboard/Sidebar rows created by
	earlier setups survive on existing sites until cleaned up here.
	"""
	if frappe.db.exists("Dashboard", "Employee Compact View"):
		frappe.delete_doc("Dashboard", "Employee Compact View", ignore_permissions=True)
	if frappe.db.exists("Page", "employee-compact-view"):
		frappe.delete_doc("Page", "employee-compact-view", ignore_permissions=True)
	if frappe.db.exists("Sidebar", "Performance"):
		sidebar = frappe.get_doc("Sidebar", "Performance")
		rows = [
			row
			for row in sidebar.items
			if not (
				row.label == "Employee Compact View"
				and row.link_type in ("Page", "Dashboard")
				and row.link_to in ("employee-compact-view", "Employee Compact View")
			)
		]
		if len(rows) != len(sidebar.items):
			sidebar.items = rows
			for index, row in enumerate(rows):
				row.idx = index + 1
			sidebar.save(ignore_permissions=True)


def add_report_icons():
	"""Give HR's report links icons so every sidebar row has one."""
	icons_by_sidebar = {
		"Shift & Attendance": {
			"Monthly Attendance Sheet": "calendar-days",
			"Shift Attendance": "calendar-range",
			"Employee Hours Utilization": "clock",
			"Project Profitability": "chart-no-axes-combined",
		},
		"Performance": {
			"Appraisal Overview": "chart-no-axes-combined",
		},
	}
	for sidebar_name, icons in icons_by_sidebar.items():
		if not frappe.db.exists("Sidebar", sidebar_name):
			continue
		doc = frappe.get_doc("Sidebar", sidebar_name)
		changed = False
		for row in doc.items:
			if row.link_type == "Report" and row.label in icons and row.icon != icons[row.label]:
				row.icon = icons[row.label]
				changed = True
		if changed:
			doc.save(ignore_permissions=True)


def ensure_biometric_user():
	"""Create the device API user/role matching the ESP32 firmware credentials."""
	if not frappe.db.exists("Role", "Biometric Device API"):
		frappe.get_doc(
			{"doctype": "Role", "role_name": "Biometric Device API", "desk_access": 0}
		).insert(ignore_permissions=True)

	email = "biometric@digital-sweep.com"
	api_key = "1c81fe4e6ccd43c"
	api_secret = "a1545f034b9a603"

	if frappe.db.exists("User", email):
		user = frappe.get_doc("User", email)
		changed = False
		if not user.enabled:
			user.enabled = 1
			changed = True
		if user.user_type != "System User":
			user.user_type = "System User"
			changed = True
		if not any(row.role == "Biometric Device API" for row in user.roles):
			user.append("roles", {"role": "Biometric Device API"})
			changed = True
		if changed:
			user.save(ignore_permissions=True)
		return

	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": "Biometric Device",
			"user_type": "System User",
			"send_welcome_email": 0,
			"api_key": api_key,
			"api_secret": api_secret,
			"roles": [{"role": "Biometric Device API"}],
		}
	).insert(ignore_permissions=True)


def ensure_biometric_device():
	"""Ensure the firmware's device row exists on every site."""

	device_id = "FP_DEVICE_001"
	capacity = 1000
	used = frappe.db.count(
		"Fingerprint Mapping",
		{"device": device_id}
	)

	values = {
		"device_id": device_id,
		"device_name": device_id,
		"enabled": 1,
		"sensor": "R307",
		"api_user": "biometric@digital-sweep.com",
		"capacity": capacity,
		"used_slots": used,
		"free_slots": max(0, capacity - used),
		"busy": 0,
	}

	if not frappe.db.exists("Biometric Device", device_id):
		doc = frappe.get_doc({"doctype": "Biometric Device", **values})
		doc.insert(ignore_permissions=True)
		return

	device = frappe.get_doc("Biometric Device", device_id)
	changed = False

	if device.busy or device.active_command:
		device.busy = 0
		device.active_command = None
		changed = True

	if changed:
		device.save(ignore_permissions=True)


def ensure_biometric_server_scripts():
    """Create the original Server Script records in the local site."""
    import json


    fixture = Path(frappe.get_app_path("ds_hrms_changes")) / "fixtures" / "biometric_server_scripts.json"
    if not fixture.exists():
        return
    for values in json.loads(fixture.read_text()):
        name = values.get("name")
        if not name:
            continue
        if frappe.db.exists("Server Script", name):
            if values.get("script_type") == "DocType Event":
                doc = frappe.get_doc("Server Script", name)
                if doc.script != values.get("script"):
                    doc.update(values)
                    doc.save(ignore_permissions=True)
            continue

        doc = frappe.get_doc(values)
        doc.insert(ignore_permissions=True)




def ensure_fingerprint_webpage():
    """Ship the Fingerprint Registration web page with the custom app."""
    import json


    fixture = Path(frappe.get_app_path("ds_hrms_changes")) / "fixtures" / "fingerprint_registration.json"
    if not fixture.exists():
        return
    values = json.loads(fixture.read_text())
    if frappe.db.exists("Web Page", values["name"]):
        return

    page = frappe.get_doc(values)
    page.insert(ignore_permissions=True)

def add_biometric_navigation():
	"""A Biometric Devices sidebar plus a dock entry on the HR dock."""
	if not frappe.db.exists("Sidebar", "Biometric Devices"):
		sidebar = frappe.get_doc(
			{
				"doctype": "Sidebar",
				"title": "Biometric Devices",
				"module": "DS HRMS Changes",
				"app": "ds_hrms_changes",
				"items": [],
			}
		)
	else:
		sidebar = frappe.get_doc("Sidebar", "Biometric Devices")
	# The HR dock only lists sidebars whose `app` is hrms, but the module must
	# stay distinct from HR's "Shift and Attendance" sidebar — sharing it makes
	# the dock's Shift & Attendance tile land on Biometric Devices.
	sidebar_needs_save = (
		sidebar.app != "hrms" or sidebar.module != "DS HRMS Changes"
	)
	sidebar.app = "hrms"
	sidebar.module = "DS HRMS Changes"
	sidebar.title = "Biometric Devices"

	items = [
		("Section Break", "DocType", None, "Devices", None),
		("Link", "DocType", "Biometric Device", "Biometric Device", "fingerprint-pattern"),
		("Link", "DocType", "Biometric Device Request", "Device Requests", "inbox"),
		("Section Break", "DocType", None, "Fingerprints", None),
		("Link", "DocType", "Fingerprint Mapping", "Fingerprint Mapping", "scan-line"),
		("Link", "DocType", "Biometric Device Command", "Device Commands", "terminal"),
		("Section Break", "DocType", None, "Sync", None),
		("Link", "Page", "biometric-sync", "Test & Sync", "refresh-cw"),
		("Link", "DocType", "Employee Checkin", "Employee Checkin", "pointer"),
	]
	# Drop links to doctypes that were replaced by the server-port.
	stale = {"Biometric Sync Log", "Biometric Fingerprint Mapping", "Biometric Command"}
	existing_links = {row.link_to for row in sidebar.items}
	changed = bool(stale & existing_links)
	sidebar.items = [row for row in sidebar.items if row.link_to not in stale]
	for type_, link_type, link_to, label, icon in items:
		row = next(
			(
				item
				for item in sidebar.items
				if item.label == label and item.type == type_ and item.link_to == link_to
			),
			None,
		)
		if not row:
			sidebar.append(
				"items",
				{
					"type": type_,
					"link_type": link_type,
					"link_to": link_to,
					"label": label,
					"icon": icon,
				},
			)
			changed = True
		elif icon and row.icon != icon:
			row.icon = icon
			changed = True
	if changed or sidebar_needs_save:
		sidebar.save(ignore_permissions=True)

	if frappe.db.exists("Dock", "hrms"):
		dock = frappe.get_doc("Dock", "hrms")
		row = next(
			(
				item
				for item in dock.items
				if item.link_type == "Sidebar" and item.link_to == "Biometric Devices"
			),
			None,
		)
		dock_changed = False
		if not row:
			dock_changed = True
			row = dock.append(
				"items",
				{
					"link_type": "Sidebar",
					"link_to": "Biometric Devices",
					"title": "Biometric Devices",
					"icon": "contacts-cards-soft",
				},
			)
		if row.title != "Biometric Devices" or row.icon != "contacts-cards-soft":
			row.title = "Biometric Devices"
			row.icon = "contacts-cards-soft"
			dock_changed = True
		if dock_changed:
			dock.save(ignore_permissions=True)


def install_setup():
	"""Run every setup step on a fresh install (install-app skips after_migrate)."""
	previous = frappe.flags.in_install
	frappe.flags.in_install = True
	try:
		create_ds_custom_fields()
		ensure_employee_document_types()
		ensure_dashboard_native_widgets()
		ensure_access_control()
		ensure_compact_page_type()
		remove_retired_compact_view()
		add_sidebar_links()
		remove_retired_page_names()
		add_report_icons()
		add_biometric_navigation()
		ensure_biometric_user()
		ensure_biometric_device()
		ensure_fingerprint_webpage()
		ensure_biometric_server_scripts()
		apply_hrms_frontend_overrides()
	finally:
		frappe.flags.in_install = previous


def apply_hrms_frontend_overrides(built_apps=None):
	"""Re-apply our overrides of HRMS Vue files after HRMS is restored/upgraded."""
	app_path = Path(frappe.get_app_path("ds_hrms_changes"))
	source = app_path / "overrides" / "hrms_frontend" / "src"
	target = Path(frappe.get_app_path("hrms")).parent / "frontend" / "src"
	if not source.exists() or not target.exists():
		return
	for file in source.rglob("*"):
		if not file.is_file():
			continue
		destination = target / file.relative_to(source)
		if not destination.exists():
			print(f"ds_hrms_changes: skip missing override target {destination.name}")
			continue
		if destination.read_bytes() != file.read_bytes():
			shutil.copy2(file, destination)
			print(f"ds_hrms_changes: applied override {destination.name}")
