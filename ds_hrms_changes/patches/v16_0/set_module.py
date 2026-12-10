import frappe

NAMES = {
	"DocType": [
		"Overtime Request",
		"Manual Attendance CheckIn Request",
		"Employee Performance Record",
	],
	"Page": [
		"employee-compact-view",
		"employee-drone-view",
		"daily-attendance-dashboard",
		"all-employees-dashboard",
	],
	"Dashboard": [
		"Employee Compact View",
		"Employee Drone View",
		"Daily Attendance Dashboard",
		"All Employees Dashboard",
	],
}


def execute():
	for doctype, names in NAMES.items():
		for name in names:
			if frappe.db.exists(doctype, name):
				frappe.db.set_value(doctype, name, "module", "DS HRMS Changes")
