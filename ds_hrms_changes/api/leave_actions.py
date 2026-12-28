# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Approve/Reject actions for Leave Application forms.

Mirrors the stock HRMS flow (set Status, save, submit) so balances, ledger
entries and attendance are handled by the upstream controller exactly as if
the approver had edited the Status dropdown and pressed Submit by hand.
"""

import frappe
from frappe import _

HR_ROLES = {"HR Manager", "HR User", "System Manager"}


@frappe.whitelist()
def set_leave_status(name: str, action: str) -> dict:
	"""Approve or reject a pending Leave Application."""
	if action not in ("approve", "reject"):
		frappe.throw(_("Unknown action"))

	doc = frappe.get_doc("Leave Application", name)
	if doc.docstatus != 0 or doc.status != "Open":
		frappe.throw(_("Only pending (Open) leave applications can be approved or rejected"))

	from ds_hrms_changes.permissions import MANAGER_ROLE, allowed_employees, employee_for_user

	is_approver = frappe.session.user == doc.leave_approver
	# A manager may also action a descendant's leave even when the named
	# leave_approver field points elsewhere - never their own.
	allowed = allowed_employees()
	is_manager_approver = bool(
		MANAGER_ROLE in frappe.get_roles()
		and allowed
		and doc.employee in allowed
		and doc.employee != employee_for_user()
	)
	if not (is_approver or is_manager_approver or (HR_ROLES & set(frappe.get_roles()))):
		frappe.throw(
			_("Only the leave approver, the employee's manager or HR can approve or reject this application"),
			frappe.PermissionError,
		)

	employee_user = frappe.db.get_value("Employee", doc.employee, "user_id")
	if (
		frappe.db.get_single_value("HR Settings", "prevent_self_leave_approval")
		and employee_user == frappe.session.user
	):
		frappe.throw(_("Self-approval for leaves is not allowed"))

	doc.status = "Approved" if action == "approve" else "Rejected"
	doc.save()
	doc.submit()
	return {"status": doc.status, "docstatus": doc.docstatus}
