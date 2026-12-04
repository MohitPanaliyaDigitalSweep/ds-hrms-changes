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
