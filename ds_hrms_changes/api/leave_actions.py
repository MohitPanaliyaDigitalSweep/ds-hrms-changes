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

	is_approver = frappe.session.user == doc.leave_approver
	if not (is_approver or (HR_ROLES & set(frappe.get_roles()))):
		frappe.throw(
			_("Only the leave approver or HR can approve or reject this application"),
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
