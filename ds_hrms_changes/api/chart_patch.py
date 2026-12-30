# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Chart data wrapper: keep our workspace charts free of the
"Last synced …" caption.

Stock behaviour: fetching chart data stamps `last_synced_on` on the
Dashboard Chart doc (frappe.utils.dashboard.generate_and_cache_results),
and the widget renders it as a subtitle. For the employee workspace
charts created by this app the caption is noise (counts are always
computed live/scoped), so after the stock fetch we clear the field
again for exactly our charts. Registered via
`override_whitelisted_methods` in hooks.py; stock charts are untouched.
"""

import frappe

OUR_CHARTS = {
	"Attendance by Month",
	"Attendance by Status",
	"Salary Slips by Month",
	"Goals by Status",
	"Leave Applications by Month",
}


@frappe.whitelist()
def get_chart(*args, **kwargs):
	from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as _get_chart

	result = _get_chart(*args, **kwargs)

	chart_name = kwargs.get("chart_name")
	if not chart_name and args and isinstance(args[0], str):
		chart_name = args[0]
	if not chart_name and isinstance(kwargs.get("chart"), dict):
		chart_name = kwargs["chart"].get("name")

	if chart_name in OUR_CHARTS and frappe.db.exists("Dashboard Chart", chart_name):
		frappe.db.set_value("Dashboard Chart", chart_name, "last_synced_on", None, update_modified=False)

	return result
