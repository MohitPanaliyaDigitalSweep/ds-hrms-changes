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
				"fieldname": "overtime_performance_section",
				"fieldtype": "Section Break",
				"insert_after": "status",
				"label": "Overtime Performance",
			},
			{
				"fieldname": "overtime_justified_hours",
				"fieldtype": "Float",
				"insert_after": "overtime_performance_section",
				"label": "Justified Overtime Hours",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_partially_justified_hours",
				"fieldtype": "Float",
				"insert_after": "overtime_justified_hours",
				"label": "Partially Justified Overtime Hours",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_not_justified_hours",
				"fieldtype": "Float",
				"insert_after": "overtime_partially_justified_hours",
				"label": "Not Justified Overtime Hours",
				"read_only": 1,
			},
			{
				"fieldname": "overtime_requests_count",
				"fieldtype": "Int",
				"insert_after": "overtime_not_justified_hours",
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


def create_ds_custom_fields():
	create_custom_fields(get_custom_fields(), ignore_validate=True)


def _add_sidebar_item(doc, after_label, item):
	if any(
		row.type == "Link"
		and row.link_type == item.get("link_type")
		and row.link_to == item.get("link_to")
		and row.label == item.get("label")
		for row in doc.items
	):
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
		},
	)
	if changed:
		attendance.save(ignore_permissions=True)

	if not frappe.db.exists("Sidebar", "Performance"):
		return
	performance = frappe.get_doc("Sidebar", "Performance")
	changed = _add_sidebar_item(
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
		},
	)
	changed |= _add_sidebar_item(
		performance,
		"Employee Performance Record",
		{"type": "Section Break", "link_type": "DocType", "label": "Dashboards"},
	)
	for name in ("Employee Drone View", "Daily Attendance Dashboard", "All Employees Dashboard"):
		changed |= _add_sidebar_item(
			performance,
			"Dashboards",
			{"type": "Link", "link_type": "Dashboard", "link_to": name, "label": name},
		)
	if changed:
		performance.save(ignore_permissions=True)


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
		destination.parent.mkdir(parents=True, exist_ok=True)
		if destination.read_bytes() != file.read_bytes():
			shutil.copy2(file, destination)
			print(f"ds_hrms_changes: applied override {destination.name}")
