# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

import frappe
from frappe import _

from ds_hrms_changes.ds_hrms_changes.doctype.manual_attendance_checkin_request.manual_attendance_checkin_request import (
	get_quota as _get_quota,
)


@frappe.whitelist()
def get_quota(employee: str, date: str | None = None) -> dict:
	"""Remaining manual attendance requests for an employee's current month."""
	if not frappe.has_permission("Employee", "read", employee):
		frappe.throw(_("Not permitted to view this employee"), frappe.PermissionError)
	return _get_quota(employee, date)
