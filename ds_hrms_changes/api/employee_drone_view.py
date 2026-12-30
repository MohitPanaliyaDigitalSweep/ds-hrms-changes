# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""Data for the Employee Drone View dashboard.

One call returns everything the dashboard needs for an employee and a calendar
year: profile, leave balances, attendance KPIs and a day-by-day event map for
the twelve month calendar.
"""

from datetime import datetime, time

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, get_last_day, get_time, nowdate

from hrms.hr.doctype.leave_application.leave_application import get_leave_details
from ds_hrms_changes.ds_hrms_changes.doctype.manual_attendance_checkin_request.manual_attendance_checkin_request import (
	get_quota as get_manual_request_quota,
)
from ds_hrms_changes.ds_hrms_changes.doctype.overtime_request.overtime_request import get_overtime_summary
from hrms.utils.holiday_list import get_holiday_dates_between_range

EVENT_STATUS = ("Present", "Work From Home", "Half Day", "On Leave", "Absent")


def get_leave_allocation(employee: str, date) -> dict:
	"""Allocation dict like get_leave_details()["leave_allocation"].

	Employees/managers no longer hold Leave Type / Leave Allocation read
	(the masters are not employee-facing and balances show on the home
	dashboard), and stock get_leave_details() tails into a Leave Type
	get_list that would now fail for them. This replicates its allocation
	math over the QB-based record helpers, which need no master reads.
	"""
	from hrms.hr.doctype.leave_application.leave_application import (
		get_leave_allocation_records,
		get_leave_balance_on,
		get_leaves_for_period,
	)

	date = getdate(date)
	records = get_leave_allocation_records(employee, date)
	precision = cint(frappe.db.get_single_value("System Settings", "float_precision")) or 2
	result = {}
	for leave_type, allocation in (records or {}).items():
		allocation = allocation or frappe._dict()
		remaining = get_leave_balance_on(
			employee,
			leave_type,
			date,
			to_date=allocation.to_date,
			consider_all_leaves_in_the_allocation_period=True,
		)
		taken = get_leaves_for_period(employee, leave_type, allocation.from_date, allocation.to_date) * -1
		result[leave_type] = {
			"total_leaves": flt(allocation.total_leaves_allocated, precision),
			"leaves_taken": flt(taken, precision),
			"remaining_leaves": flt(remaining, precision),
		}
	return result

# These identities hold Employee records on the site but must never be treated
# as employees in any dashboard, count or picker.
EXCLUDED_EMPLOYEE_NAMES = {"Developer", "Girish Rameshbhai Lakhani", "Administrator"}
EXCLUDED_USER_IDS = {
	"administrator",
	"developer@digital-sweep.com",
	"girish.lakhani@digital-sweep.com",
}


def _is_excluded_employee(employee: str) -> bool:
	if not employee or not frappe.db.exists("Employee", employee):
		return False
	row = frappe.db.get_value(
		"Employee", employee, ["employee_name", "user_id", "is_employee"], as_dict=True
	)
	if not row:
		return False
	# Unticked "Is Employee" on the Employee form excludes the person everywhere.
	if row.is_employee == 0:
		return True
	name = (row.employee_name or "").strip()
	user_id = (row.user_id or "").strip().lower()
	return name in EXCLUDED_EMPLOYEE_NAMES or user_id in EXCLUDED_USER_IDS


def _check_employee_access(employee: str) -> None:
	if not employee:
		frappe.throw(_("Select an employee"))
	if _is_excluded_employee(employee):
		frappe.throw(_("Not permitted to view this employee"), frappe.PermissionError)
	if not frappe.has_permission("Employee", "read", employee):
		frappe.throw(_("Not permitted to view this employee"), frappe.PermissionError)

	# Employees may open their own drone view, managers also every descendant
	# in their reports_to tree; HR and admins can open any.
	from ds_hrms_changes.permissions import allowed_employees

	allowed = allowed_employees()
	if allowed is not None and employee not in allowed:
		frappe.throw(_("Not permitted to view this employee"), frappe.PermissionError)


def _as_seconds(value) -> int | None:
	if not value:
		return None
	t = get_time(value)
	if isinstance(t, time):
		return t.hour * 3600 + t.minute * 60 + t.second
	return None


def _format_seconds(seconds: int | None) -> str | None:
	if seconds is None:
		return None
	seconds = int(seconds)
	return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}"


def _today_summary(employee: str) -> dict:
	"""Today's attendance and live punches, independent of the year filter."""
	today = getdate(nowdate())
	attendance = frappe.db.get_value(
		"Attendance",
		{"employee": employee, "attendance_date": today, "docstatus": 1},
		["status", "in_time", "out_time", "working_hours", "late_entry", "early_exit", "leave_type"],
		as_dict=True,
	) or frappe._dict()
	logs = frappe.get_list(
		"Employee Checkin",
		filters={
			"employee": employee,
			"time": ["between", [f"{today} 00:00:00", f"{today} 23:59:59"]],
		},
		fields=["time", "log_type"],
		order_by="time asc",
		limit_page_length=0,
	)
	first_in = next((str(log.time) for log in logs if (log.log_type or "").lower() == "in"), None)
	last_out = next(
		(str(log.time) for log in reversed(logs) if (log.log_type or "").lower() == "out"), None
	)
	ins = _as_seconds(attendance.get("in_time")) if attendance.get("in_time") else None
	outs = _as_seconds(attendance.get("out_time")) if attendance.get("out_time") else None
	if ins is None and first_in:
		ins = _as_seconds(first_in[11:19])
	if outs is None and last_out:
		outs = _as_seconds(last_out[11:19])
	hours = flt(attendance.get("working_hours"))
	if not hours and ins is not None and outs is not None and outs >= ins:
		hours = round((outs - ins) / 3600, 2)
	shift_name = frappe.db.get_value("Employee", employee, "default_shift")
	shift_start = shift_end = None
	if shift_name and frappe.db.exists("Shift Type", shift_name):
		shift = frappe.get_cached_doc("Shift Type", shift_name)
		shift_start = str(shift.start_time)[:5] if shift.start_time else None
		shift_end = str(shift.end_time)[:5] if shift.end_time else None
	return {
		"date": str(today),
		"status": attendance.get("status"),
		"leave_type": attendance.get("leave_type"),
		"in_time": _format_seconds(ins),
		"out_time": _format_seconds(outs),
		"hours": hours,
		"late": bool(cint(attendance.get("late_entry"))),
		"early": bool(cint(attendance.get("early_exit"))),
		"punches": len(logs),
		"shift": {"name": shift_name, "start": shift_start, "end": shift_end},
		"punch_list": [
			{"time": str(log.time)[11:16], "type": (log.log_type or "").upper()} for log in logs
		],
	}


@frappe.whitelist()
def get_employee_day_timeline(employee: str, date: str | None = None) -> dict:
	"""Detailed punch timeline for one employee on one day (Today's Overview tab).

	Returns the day summary plus every IN/OUT punch and the paired
	IN -> OUT sessions (an unmatched IN stays open / pending checkout), so the
	tab can render a clear check-in to check-out timeline for any past date.
	"""
	_check_employee_access(employee)
	day = getdate(date or nowdate())
	if day > getdate(nowdate()):
		frappe.throw(_("Date cannot be in the future"))
	day_str = str(day)

	attendance = frappe.db.get_value(
		"Attendance",
		{"employee": employee, "attendance_date": day_str, "docstatus": 1},
		[
			"status",
			"in_time",
			"out_time",
			"working_hours",
			"late_entry",
			"early_exit",
			"leave_type",
			"shift",
		],
		as_dict=True,
	) or frappe._dict()

	logs = frappe.get_list(
		"Employee Checkin",
		filters={
			"employee": employee,
			"time": ["between", [f"{day_str} 00:00:00", f"{day_str} 23:59:59"]],
		},
		fields=["time", "log_type"],
		order_by="time asc",
		limit_page_length=0,
	)

	# Pair IN -> OUT punches in order; a trailing IN without OUT is open.
	sessions = []
	punches = []
	open_in = None
	worked_mins = out_mins = 0
	last_out_moment = None
	for log in logs:
		kind = (log.log_type or "").lower()
		ts = str(log.time)
		punches.append({"time": ts[11:16], "type": kind.upper(), "full_time": ts})
		try:
			moment = datetime.fromisoformat(ts)
		except ValueError:
			continue
		if kind == "in":
			if last_out_moment is not None:
				out_mins += max(0, int((moment - last_out_moment).total_seconds() // 60))
				last_out_moment = None
			open_in = (ts, moment)
		elif kind == "out":
			if open_in is not None:
				duration = max(0, int((moment - open_in[1]).total_seconds() // 60))
				worked_mins += duration
				sessions.append(
					{
						"in_time": open_in[0],
						"out_time": ts,
						"worked_mins": duration,
						"pending": False,
					}
				)
				open_in = None
			last_out_moment = moment
	if open_in is not None:
		sessions.append(
			{"in_time": open_in[0], "out_time": None, "worked_mins": 0, "pending": True}
		)

	first_in = sessions[0]["in_time"] if sessions else None
	if not first_in:
		first_in = next(
			(str(log.time) for log in logs if (log.log_type or "").lower() == "in"), None
		)
	last_out = next(
		(str(log.time) for log in reversed(logs) if (log.log_type or "").lower() == "out"),
		None,
	)
	if not first_in:
		last_out = None

	status = attendance.get("status")
	if not status:
		leave = frappe.db.exists(
			"Leave Application",
			{
				"employee": employee,
				"docstatus": 1,
				"status": "Approved",
				"from_date": ["<=", day_str],
				"to_date": [">=", day_str],
			},
		)
		status = "On Leave" if leave else ("Present" if first_in else None)

	shift_name = attendance.get("shift") or frappe.db.get_value(
		"Employee", employee, "default_shift"
	)
	shift = {"name": shift_name, "start": None, "end": None}
	if shift_name and frappe.db.exists("Shift Type", shift_name):
		shift_doc = frappe.get_cached_doc("Shift Type", shift_name)
		shift["start"] = str(shift_doc.start_time)[:5] if shift_doc.start_time else None
		shift["end"] = str(shift_doc.end_time)[:5] if shift_doc.end_time else None

	return {
		"date": day_str,
		"status": status,
		"leave_type": attendance.get("leave_type"),
		"in_time": _format_seconds(_as_seconds(first_in[11:19]) if first_in else None),
		"out_time": _format_seconds(_as_seconds(last_out[11:19]) if last_out else None),
		"hours": flt(attendance.get("working_hours"))
		or round(worked_mins / 60, 2),
		"worked_mins": worked_mins,
		"out_mins": out_mins,
		"sessions": len(sessions),
		"punches": len(logs),
		"late": bool(cint(attendance.get("late_entry"))),
		"early": bool(cint(attendance.get("early_exit"))),
		"shift": shift,
		"punches_list": punches,
		"sessions_list": sessions,
	}


@frappe.whitelist()
def get_employee_options() -> list[dict]:
	"""Employees the current user may pick in the dashboard's first input.

	Managers default to their own account in lists (permission query
	conditions), but descendant selection here is manual - so fetch with
	get_all and scope to the allowed tree explicitly in code.
	"""
	from ds_hrms_changes.permissions import allowed_employees

	allowed = allowed_employees()
	employees = frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=["name", "employee_name", "image", "designation", "department", "user_id", "is_employee"],
		order_by="employee_name asc",
		limit_page_length=1000,
	)
	return [
		emp
		for emp in employees
		if emp.is_employee != 0
		and (allowed is None or emp.name in allowed)
		and (emp.employee_name or "").strip() not in EXCLUDED_EMPLOYEE_NAMES
		and (emp.user_id or "").strip().lower() not in EXCLUDED_USER_IDS
	]


@frappe.whitelist()
def get_years() -> list[int]:
	"""Years that have attendance, newest first, plus the current year."""
	years = frappe.db.sql(
		"""SELECT DISTINCT YEAR(attendance_date) AS y
		FROM `tabAttendance` WHERE docstatus = 1 ORDER BY y DESC""",
		pluck=True,
	)
	current = getdate(nowdate()).year
	return sorted({int(y) for y in years if y} | {current}, reverse=True)


@frappe.whitelist()
def get_drone_view(
	employee: str, year: int | str | None = None, month: int | str | None = None
) -> dict:
	"""Everything the Employee Drone View needs for one employee, year and month.

	The calendar always covers the full year; KPIs are scoped to `month` when it
	is provided (0/None means the whole year).
	"""
	_check_employee_access(employee)

	year = cint(year) if year else getdate(nowdate()).year
	if year < 2000 or year > 2100:
		frappe.throw(_("Invalid year"))
	month = cint(month)
	if month and not 1 <= month <= 12:
		frappe.throw(_("Invalid month"))

	from_date = f"{year}-01-01"
	to_date = f"{year}-12-31"
	scope_from = f"{year}-{month:02d}-01" if month else from_date
	scope_to = (
		f"{year}-{month:02d}-{get_last_day(scope_from).day:02d}" if month else to_date
	)
	today = getdate(nowdate())
	as_of = min(getdate(scope_to), today)
	# Requests and overtime follow the dropdown exactly: the selected month
	# (even a future one), otherwise the current month.
	kpi_as_of = getdate(scope_to) if month else today

	emp = frappe.get_doc("Employee", employee)
	profile = {
		"name": emp.name,
		"employee_name": emp.employee_name,
		"image": emp.image,
		"designation": emp.designation,
		"department": emp.department,
		"company": emp.company,
		"status": emp.status,
		"date_of_joining": emp.date_of_joining,
		"reports_to": emp.reports_to,
		"branch": emp.get("branch"),
		"user_id": emp.user_id,
		# Contact + personal
		"personal_email": emp.get("personal_email"),
		"company_email": emp.get("company_email"),
		"cell_number": emp.get("cell_number"),
		"date_of_birth": emp.get("date_of_birth"),
		"gender": emp.get("gender"),
		"marital_status": emp.get("marital_status"),
		"blood_group": emp.get("blood_group"),
		# Employment
		"employment_type": emp.get("employment_type"),
		"default_shift": emp.get("default_shift"),
		"relieving_date": emp.get("relieving_date"),
		"contract_end_date": emp.get("contract_end_date"),
		# Family (custom fields from our app)
		"father_name": emp.get("father_name"),
		"father_occupation": emp.get("father_occupation"),
		"mother_name": emp.get("mother_name"),
		"mother_occupation": emp.get("mother_occupation"),
		"spouse_name": emp.get("spouse_name"),
		"spouse_date_of_birth": emp.get("spouse_date_of_birth"),
		"marriage_anniversary_date": emp.get("marriage_anniversary_date"),
		"number_of_children": emp.get("number_of_children"),
		# Documents summary (types present vs required)
		"documents": [
			{
				"document_type": row.document_type,
				"status": row.status,
				"has_attachment": bool(row.attachment),
			}
			for row in (emp.get("documents") or [])
		],
		"required_documents": frappe.get_all(
			"Employee Document Type", filters={"is_required": 1}, pluck="name"
		)
		if frappe.db.exists("DocType", "Employee Document Type")
		else [],
	}

	attendance = frappe.get_list(
		"Attendance",
		filters={
			"employee": employee,
			"attendance_date": ["between", [from_date, to_date]],
			"docstatus": 1,
		},
		fields=[
			"name",
			"attendance_date",
			"status",
			"late_entry",
			"early_exit",
			"in_time",
			"out_time",
			"working_hours",
			"half_day_status",
			"leave_type",
			"leave_application",
		],
		order_by="attendance_date asc",
		limit_page_length=0,
	)

	# Live punches: first IN and last OUT per day, so the calendar tooltip and
	# the drill-down popup show real times even when Attendance was never
	# stamped with them.
	checkins: dict[str, dict] = {}
	for log in frappe.get_list(
		"Employee Checkin",
		filters={
			"employee": employee,
			"time": ["between", [f"{from_date} 00:00:00", f"{to_date} 23:59:59"]],
		},
		fields=["time", "log_type"],
		order_by="time asc",
		limit_page_length=0,
	):
		row = checkins.setdefault(str(getdate(log.time)), {})
		log_type = (log.log_type or "").lower()
		row[f"last_{log_type}"] = str(log.time)
		row.setdefault(f"first_{log_type}", str(log.time))

	events = {}
	counts = {status: 0 for status in EVENT_STATUS}
	late_entries = early_exits = half_days_absent = 0
	in_seconds, out_seconds, total_hours, worked_days = [], [], 0.0, 0

	for log in attendance:
		date = str(log.attendance_date)
		status = log.status
		if status in counts:
			counts[status] += 1

		late = cint(log.late_entry)
		early = cint(log.early_exit)
		late_entries += late
		early_exits += early
		half_days_absent += int(status == "Half Day" and log.half_day_status == "Absent")

		ins, outs = _as_seconds(log.in_time), _as_seconds(log.out_time)
		live = checkins.get(date) or {}
		if ins is None and live.get("first_in"):
			ins = _as_seconds(live["first_in"][11:19])
		if outs is None and live.get("last_out"):
			outs = _as_seconds(live["last_out"][11:19])
		hours = flt(log.working_hours)
		if not hours and ins is not None and outs is not None and outs >= ins:
			hours = round((outs - ins) / 3600, 2)
		if ins is not None:
			in_seconds.append(ins)
		if outs is not None:
			out_seconds.append(outs)
		if hours:
			total_hours += hours

		events[date] = {
			"status": status,
			"late": late,
			"early": early,
			"in_time": _format_seconds(ins),
			"out_time": _format_seconds(outs),
			"hours": hours,
			"half_day_status": log.half_day_status,
			"leave_type": log.leave_type,
			"doctype": "Attendance",
			"name": log.name,
		}

	# Leave applications fill days where attendance was not marked.
	leaves = frappe.get_list(
		"Leave Application",
		filters={
			"employee": employee,
			"docstatus": 1,
			"status": "Approved",
			"from_date": ["<=", to_date],
			"to_date": [">=", from_date],
		},
		fields=["name", "leave_type", "from_date", "to_date"],
		limit_page_length=0,
	)
	for leave in leaves:
		date = getdate(leave.from_date)
		end = getdate(leave.to_date)
		while date <= end:
			key = str(date)
			if key not in events:
				events[key] = {
					"status": "On Leave",
					"leave_type": leave.leave_type,
					"doctype": "Leave Application",
					"name": leave.name,
				}
			date = frappe.utils.add_days(date, 1)

	# Non-working days from the employee's assigned Holiday List.
	try:
		holidays = get_holiday_dates_between_range(
			employee, from_date, to_date, as_dict=True, raise_exception_for_holiday_list=False
		)
	except Exception:
		holidays = []
	for holiday in holidays:
		key = str(holiday.holiday_date)
		if key not in events:
			events[key] = {
				"status": "Weekly Off" if cint(holiday.weekly_off) else "Holiday",
				"description": holiday.description,
				"doctype": "Holiday List",
				"name": holiday.parent,
			}

	# KPIs are computed from the events inside the selected scope so the month
	# filter changes the numbers without shrinking the full-year calendar.
	scoped_events = {
		key: value
		for key, value in events.items()
		if scope_from <= key <= scope_to
	}
	counts = {status: 0 for status in EVENT_STATUS}
	late_entries = early_exits = half_days_absent = 0
	in_seconds, out_seconds, total_hours, counted = [], [], 0.0, 0

	for event in scoped_events.values():
		status = event.get("status")
		if status in counts:
			counts[status] += 1
		late_entries += cint(event.get("late"))
		early_exits += cint(event.get("early"))
		half_days_absent += int(
			status == "Half Day" and event.get("half_day_status") == "Absent"
		)
		if event.get("hours"):
			total_hours += flt(event.get("hours"))
		if status in ("Present", "Work From Home", "Half Day"):
			counted += 1
		for field, bucket in (("in_time", in_seconds), ("out_time", out_seconds)):
			value = event.get(field)
			if value:
				seconds = _as_seconds(value)
				if seconds is not None:
					bucket.append(seconds)

	worked = (
		counts["Present"]
		+ counts["Work From Home"]
		+ (counts["Half Day"] - half_days_absent) * 0.5
	)
	working_days = counts["Present"] + counts["Work From Home"] + counts["Half Day"] + counts["Absent"]

	kpis = {
		"present": counts["Present"] + counts["Work From Home"],
		"half_day": counts["Half Day"],
		"absent": counts["Absent"],
		"on_leave": counts["On Leave"],
		"late_entries": late_entries,
		"early_exits": early_exits,
		"avg_in_time": _format_seconds(sum(in_seconds) / len(in_seconds)) if in_seconds else None,
		"avg_out_time": _format_seconds(sum(out_seconds) / len(out_seconds)) if out_seconds else None,
		"total_hours": round(total_hours, 1),
		"avg_hours": round(total_hours / counted, 1) if counted else 0,
		"attendance_rate": round(worked / working_days * 100, 1) if working_days else 0,
		"marked_days": sum(counts.values()),
	}

	try:
		# Leave balance is a running figure as of today: the calendar's
		# month/year filter must not change it.
		allocation = get_leave_allocation(employee, today)
	except Exception:
		allocation = {}
	leaves_balance = [
		{
			"leave_type": leave_type,
			"allocated": flt(data.get("total_leaves")),
			"taken": flt(data.get("leaves_taken")),
			"balance": flt(data.get("remaining_leaves")),
		}
		for leave_type, data in allocation.items()
	]

	manual_quota = get_manual_request_quota(employee, kpi_as_of)
	manual_quota["total_all_time"] = frappe.db.count(
		"Manual Attendance CheckIn Request", {"employee": employee}
	)
	manual_quota["recent"] = frappe.get_list(
		"Manual Attendance CheckIn Request",
		filters={"employee": employee},
		fields=[
			"name",
			"date",
			"check_in",
			"check_out",
			"status",
			"reason",
			"override_monthly_limit",
		],
		order_by="date desc",
		limit=5,
	)

	return {
		"profile": profile,
		"year": year,
		"month": month,
		"month_events": scoped_events,
		"events": events,
		"kpis": kpis,
		"leaves": leaves_balance,
		"manual_requests": manual_quota,
		"overtime": get_overtime_summary(employee, str(kpi_as_of)),
		"today": _today_summary(employee),
	}
