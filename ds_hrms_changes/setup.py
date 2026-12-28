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
# row access is still limited to their own records by permissions.py.
EMPLOYEE_DOC_PERMS = {
	"Employee": {"read": 1},
	"Employee Checkin": {"read": 1},
	"Attendance": {"read": 1},
	"Leave Application": {"read": 1, "write": 1, "create": 1},
	"Leave Allocation": {"read": 1},
	"Salary Slip": {"read": 1, "print": 1},
	"Manual Attendance CheckIn Request": {"read": 1, "write": 1, "create": 1},
	"Overtime Request": {"read": 1, "write": 1},
	"Goal": {"read": 1, "write": 1, "create": 1},
	"KRA": {"read": 1, "write": 1, "create": 1},
	"File": {"read": 1, "write": 1, "create": 1},
	# Read-only masters the allowed forms link to.
	"Leave Type": {"read": 1},
	"Holiday List": {"read": 1},
	"Company": {"read": 1},
	"Department": {"read": 1},
	"Designation": {"read": 1},
	"Branch": {"read": 1},
	"Shift Type": {"read": 1},
	"Employment Type": {"read": 1},
	"Gender": {"read": 1},
	"Salary Component": {"read": 1},
	"Employee Document Type": {"read": 1},
	"Appraisal Cycle": {"read": 1},
}
MANAGER_EXTRA_PERMS = {"Employee Performance Record": {"read": 1}}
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
	desired["if_owner"] = 0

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


def sync_manager_role_for_employee(doc, method=None):
	"""Give the Employee Manager role only to employees who have reports."""
	from ds_hrms_changes.permissions import MANAGER_ROLE

	if not doc.get("user_id"):
		return
	_sync_employee_blocked_modules(doc.user_id)
	has_reports = frappe.db.exists("Employee", {"reports_to": doc.name})
	if has_reports:
		_add_role(doc.user_id, MANAGER_ROLE)
	else:
		_remove_role(doc.user_id, MANAGER_ROLE)


# Modules an employee's desk may show. Everything else is blocked per user
# (User.block_modules) so the desk is blank apart from their own HR records
# and the analytics homepage under Performance.
EMPLOYEE_VISIBLE_MODULES = {
	"Performance",
	"Leaves",
	"Payroll",
	"HR Setup",
	"Shift and Attendance",
	"Data",
	"DS HRMS Changes",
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
	if frappe.db.exists("Module Profile", EMPLOYEE_MODULE_PROFILE):
		doc = frappe.get_doc("Module Profile", EMPLOYEE_MODULE_PROFILE)
		if {row.module for row in (doc.get("block_modules") or [])} != set(blocked):
			doc.block_modules = [{"module": module} for module in blocked]
			doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(
			{
				"doctype": "Module Profile",
				"module_profile_name": EMPLOYEE_MODULE_PROFILE,
				"block_modules": [{"module": module} for module in blocked],
			}
		).insert(ignore_permissions=True)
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
		_revoke_unlisted_employee_perms(role, set(perms))

	_restrict_reports_for_employees()
	for role in EMPLOYEE_ROLES:
		for user in frappe.get_all(
			"Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent"
		):
			_sync_employee_blocked_modules(user)

	# One landing place for every employee: the Drone View page.
	for role in (*EMPLOYEE_ROLES, MANAGER_ROLE):
		if frappe.db.exists("Role", role):
			frappe.db.set_value("Role", role, "home_page", DRONE_HOME)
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

	# Keep the manager role in sync with the reports_to tree.
	managers = set(
		frappe.db.sql(
			"SELECT DISTINCT reports_to FROM `tabEmployee` WHERE reports_to IS NOT NULL AND reports_to != ''",
			pluck=True,
		)
	)
	users_with_role = set(
		frappe.get_all(
			"Has Role",
			filters={"role": MANAGER_ROLE, "parenttype": "User"},
			pluck="parent",
		)
	)
	for employee in managers:
		user = frappe.db.get_value("Employee", employee, "user_id")
		if user:
			_add_role(user, MANAGER_ROLE)
	for user in users_with_role - {frappe.db.get_value("Employee", e, "user_id") for e in managers}:
		_remove_role(user, MANAGER_ROLE)


def create_ds_custom_fields():
	create_custom_fields(get_custom_fields(), ignore_validate=True)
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
