# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Validation hooks for the stock Employee doctype, owned by this app."""

import frappe
from frappe import _

HR_ROLES = {"HR Manager", "HR User", "System Manager"}


def validate_employee_documents(doc, method=None):
	"""HR saves of active employees must carry every required document.

	Document types flagged ``is_required`` on Employee Document Type (created
	in setup: Aadhaar Card, PAN Card, Passport, 10th/12th Marksheets and
	Degree Certificate) must each have an attached file in the Documents
	table. New records are exempt so onboarding/import flows keep working,
	and non-HR (self-service) edits are never blocked by missing documents.

	Enforcement is controlled by HR Settings > "Enforce Mandatory Employee
	Documents" (default OFF for now): while off, missing documents never
	block a save; flip it on to make them mandatory again.
	"""
	if doc.is_new():
		return
	if not (HR_ROLES & set(frappe.get_roles())):
		return
	if doc.status != "Active":
		return
	if not frappe.db.get_single_value("HR Settings", "ds_enforce_required_documents"):
		return

	required = frappe.get_all(
		"Employee Document Type", filters={"is_required": 1}, pluck="name"
	)
	if not required:
		return

	given = {
		row.get("document_type")
		for row in (doc.get("documents") or [])
		if row.get("attachment")
	}
	missing = [name for name in required if name not in given]
	if missing:
		frappe.throw(
			_("Please attach the mandatory documents in the Documents section: {0}").format(
				", ".join(missing)
			)
		)
