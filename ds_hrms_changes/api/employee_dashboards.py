# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""Backing data for the Daily Attendance and All Employees dashboards."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from hrms.hr.doctype.leave_application.leave_application import get_leave_details
from hrms.utils.holiday_list import get_holiday_dates_between_range

DOCTYPE = "Manual Attendance CheckIn Request"


def _require_hr() -> None:
	if not ({"HR Manager", "HR User", "System Manager"} & set(frappe.get_roles())):
		frappe.throw(_("You do not have access to this dashboard"), frappe.PermissionError)


def _active_employees() -> list[dict]:
	return frappe.get_list(
		"Employee",
		filters={"status": "Active"},
		fields=[
			"name",
			"employee_name",
			"image",
			"designation",
			"department",
			"company",
			"status",
			"reports_to",
			"date_of_joining",
		],
		order_by="employee_name asc",
		limit_page_length=0,
	)


def _holiday_for(employee: str, date: str) -> str | None:
	try:
		holidays = get_holiday_dates_between_range(
			employee, date, date, as_dict=True, raise_exception_for_holiday_list=False
		)
	except Exception:
		return None
	if not holidays:
		return None
	return "Weekly Off" if frappe.utils.cint(holidays[0].weekly_off) else "Holiday"


def _shift_for(employee: str, date: str) -> str | None:
	return frappe.db.get_value(
		"Shift Assignment",
		{"employee": employee, "docstatus": 1, "start_date": ["<=", date]},
		"shift_type",
		order_by="start_date desc",
	)


def _checkins_by_employee(date: str) -> dict[str, dict]:
	logs = frappe.get_list(
		"Employee Checkin",
		filters=[["time", "between", [f"{date} 00:00:00", f"{date} 23:59:59"]]],
		fields=["employee", "log_type", "time"],
		order_by="time asc",
		limit_page_length=0,
	)
	result: dict[str, dict] = {}
	for log in logs:
		row = result.setdefault(log.employee, {})
		row[f"last_{log.log_type.lower()}"] = str(log.time)
		row.setdefault(f"first_{log.log_type.lower()}", str(log.time))
	return result


def _pending_requests() -> list[dict]:
	return frappe.get_list(
		DOCTYPE,
		filters={"docstatus": 0},
		fields=[
			"name",
			"employee",
			"employee_name",
			"date",
			"check_in",
			"check_out",
			"reason",
			"explanation",
			"override_monthly_limit",
			"creation",
		],
		order_by="creation asc",
		limit_page_length=0,
	)


@frappe.whitelist()
def get_daily_dashboard(date: str | None = None) -> dict:
	"""A single date's attendance picture across all active employees."""
	_require_hr()
	date = str(getdate(date or nowdate()))

	employees = _active_employees()
	attendance = {
		row.employee: row
		for row in frappe.get_list(
			"Attendance",
			filters={"attendance_date": date, "docstatus": 1},
			fields=[
				"employee",
				"name",
				"status",
				"in_time",
				"out_time",
				"working_hours",
				"late_entry",
				"early_exit",
				"shift",
				"half_day_status",
			],
			limit_page_length=0,
		)
	}
	checkins = _checkins_by_employee(date)

	rows = []
	counts = {status: 0 for status in ("Present", "Work From Home", "Half Day", "On Leave", "Absent")}
	late = early = 0
	shifts: dict[str, int] = {}

	for emp in employees:
		att = attendance.get(emp.name)
		logs = checkins.get(emp.name, {})
		holiday = _holiday_for(emp.name, date)
		shift = (att and att.shift) or _shift_for(emp.name, date)
		if shift:
			shifts[shift] = shifts.get(shift, 0) + 1

		status = att.status if att else (holiday or "Not Marked")
		if att:
			if att.status in counts:
				counts[att.status] += 1
			late += frappe.utils.cint(att.late_entry)
			early += frappe.utils.cint(att.early_exit)

		rows.append(
			{
				**emp,
				"attendance": att.name if att else None,
				"status": status,
				"in_time": str(att.in_time) if att and att.in_time else None,
				"out_time": str(att.out_time) if att and att.out_time else None,
				"working_hours": att.working_hours if att else 0,
				"late_entry": bool(att and frappe.utils.cint(att.late_entry)),
				"early_exit": bool(att and frappe.utils.cint(att.early_exit)),
				"check_in": logs.get("last_in"),
				"check_out": logs.get("last_out"),
				"shift": shift,
				"holiday": holiday,
			}
		)

	kpis = {
		"total_employees": len(employees),
		"present": counts["Present"] + counts["Work From Home"],
		"half_day": counts["Half Day"],
		"on_leave": counts["On Leave"],
		"absent": counts["Absent"],
		"not_marked": sum(1 for row in rows if row["status"] == "Not Marked"),
		"late_entries": late,
		"early_exits": early,
		"pending_requests": len(_pending_requests()),
		"holidays": sum(1 for row in rows if row["holiday"]),
	}

	return {
		"date": date,
		"employees": rows,
		"kpis": kpis,
		"requests": _pending_requests(),
		"shifts": [{"shift": name, "count": count} for name, count in shifts.items()],
	}


def _leave_summary(employee: str, date: str) -> dict:
	try:
		allocation = get_leave_details(employee, getdate(date)).get("leave_allocation", {})
	except Exception:
		allocation = {}
	total = sum(frappe.utils.flt(data.get("remaining_leaves")) for data in allocation.values())
	return {
		"total": round(total, 1),
		"by_type": {
			leave_type: frappe.utils.flt(data.get("remaining_leaves"))
			for leave_type, data in allocation.items()
		},
	}


@frappe.whitelist()
def get_all_employees_dashboard(date: str | None = None) -> dict:
	"""All active employees with today's state and leave balances."""
	_require_hr()
	date = str(getdate(date or nowdate()))
	employees = _active_employees()
	attendance = {
		row.employee: row
		for row in frappe.get_list(
			"Attendance",
			filters={"attendance_date": date, "docstatus": 1},
			fields=[
				"employee",
				"status",
				"in_time",
				"out_time",
				"late_entry",
				"early_exit",
				"shift",
			],
			limit_page_length=0,
		)
	}
	checkins = _checkins_by_employee(date)

	rows = []
	for emp in employees:
		att = attendance.get(emp.name)
		logs = checkins.get(emp.name, {})
		rows.append(
			{
				**emp,
				"attendance_status": att.status if att else "Not Marked",
				"check_in": logs.get("last_in"),
				"check_out": logs.get("last_out"),
				"late_entry": bool(att and frappe.utils.cint(att.late_entry)),
				"early_exit": bool(att and frappe.utils.cint(att.early_exit)),
				"shift": (att and att.shift) or _shift_for(emp.name, date),
				"leave": _leave_summary(emp.name, date),
			}
		)

	return {"date": date, "employees": rows}


@frappe.whitelist()
def update_request_status(name: str, action: str) -> dict:
	"""HR approves or rejects a pending manual attendance request."""
	_require_hr()
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.docstatus != 0:
		frappe.throw(_("Only pending requests can be actioned"))
	if action == "approve":
		doc.submit()
	elif action == "reject":
		frappe.db.set_value(DOCTYPE, name, {"docstatus": 2, "status": "Rejected"})
	else:
		frappe.throw(_("Unknown action"))
	return {"status": frappe.db.get_value(DOCTYPE, name, "status")}
