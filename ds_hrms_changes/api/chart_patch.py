# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Chart/card data wrappers (registered via override_whitelisted_methods).

1. Keep our workspace charts free of the "Last synced …" caption:
   stock fetching stamps `last_synced_on`, which the widget renders as
   a subtitle. For our charts we clear the field after the stock fetch.
2. Manager aggregates default to the manager's OWN account: for
   manager sessions, Document-type chart/card fetches get an explicit
   `employee = own` filter injected (and bypass the shared chart cache
   via the undecorated function), so cards/charts never show
   manager+descendants combined totals by default. Descendant data
   remains available manually (analytics picker, doc links, approvals);
   HR/admin fetches are unchanged. Report-type charts are untouched
   (managers hold no report permission on them).
"""

import json

import frappe

OUR_CHARTS = {
	"Attendance by Month",
	"Attendance by Status",
	"Goals by Status",
	"Leave Applications by Month",
}


def _manager_own_employee():
	from ds_hrms_changes.permissions import employee_for_user, is_manager, is_unrestricted

	user = frappe.session.user
	if not user or user == "Guest" or is_unrestricted(user) or not is_manager(user):
		return None
	return employee_for_user(user) or None


def _with_own_filter(filters, doctype, own):
	parsed = frappe.parse_json(filters) if isinstance(filters, str) else filters
	if isinstance(parsed, dict):
		rows = [[doctype, key, "=", value] for key, value in parsed.items()]
	elif isinstance(parsed, list):
		rows = [list(row) for row in parsed]
	else:
		rows = []
	rows.append([doctype, "employee", "=", own])
	return json.dumps(rows)


def _clear_synced(chart_name):
	if chart_name in OUR_CHARTS and frappe.db.exists("Dashboard Chart", chart_name):
		frappe.db.set_value("Dashboard Chart", chart_name, "last_synced_on", None, update_modified=False)


@frappe.whitelist()
def get_chart(*args, **kwargs):
	from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as _get_chart

	chart_name = kwargs.get("chart_name")
	if not chart_name and args and isinstance(args[0], str):
		chart_name = args[0]
	if not chart_name and isinstance(kwargs.get("chart"), dict):
		chart_name = kwargs["chart"].get("name")

	own = _manager_own_employee()
	if own and chart_name and frappe.db.exists("Dashboard Chart", chart_name):
		info = frappe.db.get_value(
			"Dashboard Chart", chart_name, ["chart_type", "document_type"], as_dict=True
		) or {}
		doctype = info.get("document_type")
		if info.get("chart_type") != "Report" and doctype and frappe.get_meta(doctype).has_field("employee"):
			kwargs = dict(kwargs)
			kwargs["filters"] = _with_own_filter(kwargs.get("filters"), doctype, own)
			# Bypass cache_source: cached results are not manager-scoped.
			result = getattr(_get_chart, "__wrapped__", _get_chart)(*args, **kwargs)
			_clear_synced(chart_name)
			return result

	result = _get_chart(*args, **kwargs)
	_clear_synced(chart_name)
	return result


@frappe.whitelist()
def get_number_card_result(doc=None, filters=None, to_date=None, *args, **kwargs):
	from frappe.desk.doctype.number_card.number_card import get_result as _get_result

	own = _manager_own_employee()
	if own:
		card_name = doc.get("name") if isinstance(doc, dict) else doc if isinstance(doc, str) else getattr(doc, "name", None)
		info = frappe.db.get_value("Number Card", card_name, ["type", "document_type"], as_dict=True) if card_name and frappe.db.exists("Number Card", card_name) else None
		if info and info.get("type") == "Document Type" and info.get("document_type"):
			if frappe.get_meta(info.document_type).has_field("employee"):
				filters = _with_own_filter(filters, info.document_type, own)

	return _get_result(doc, filters, to_date)
