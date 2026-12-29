# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""Backing data for the Daily Attendance and All Employees dashboards."""

import calendar
from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, get_time, getdate, nowdate

from hrms.hr.doctype.leave_application.leave_application import get_leave_details
from hrms.utils.holiday_list import get_holiday_dates_between_range

DOCTYPE = "Manual Attendance CheckIn Request"

# These identities hold Employee records on the site but must never be treated
# as employees in any dashboard, count or picker.
EXCLUDED_EMPLOYEE_NAMES = {"Developer", "Girish Rameshbhai Lakhani", "Administrator"}
EXCLUDED_USER_IDS = {
	"administrator",
	"developer@digital-sweep.com",
	"girish.lakhani@digital-sweep.com",
}


def _is_excluded_employee(row) -> bool:
	name = (row.get("employee_name") or "").strip()
	user_id = (row.get("user_id") or "").strip().lower()
	# Unticked "Is Employee" on the Employee form excludes the person everywhere.
	if row.get("is_employee") == 0:
		return True
	return name in EXCLUDED_EMPLOYEE_NAMES or user_id in EXCLUDED_USER_IDS


def _require_hr() -> None:
	if not ({"HR Manager", "HR User", "System Manager"} & set(frappe.get_roles())):
		frappe.throw(_("You do not have access to this dashboard"), frappe.PermissionError)


def _require_dashboard_access() -> None:
	"""HR/admin, or a manager (rows stay scoped to their tree by the
	permission query conditions on every list inside these APIs)."""
	roles = set(frappe.get_roles())
	if roles & {"HR Manager", "HR User", "System Manager", "Employee Manager"}:
		return
	frappe.throw(_("You do not have access to this dashboard"), frappe.PermissionError)


def _require_employee_access(employee: str) -> None:
	"""HR/admin anywhere; managers only within their reports_to tree."""
	from ds_hrms_changes.permissions import allowed_employees

	roles = set(frappe.get_roles())
	if roles & {"HR Manager", "HR User", "System Manager"}:
		return
	allowed = allowed_employees()
	if allowed is None or employee in allowed:
		return
	frappe.throw(_("You do not have access to this employee"), frappe.PermissionError)


def _active_employees() -> list[dict]:
	employees = frappe.get_list(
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
			"user_id",
			"is_employee",
		],
		order_by="employee_name asc",
		limit_page_length=0,
	)
	return [emp for emp in employees if not _is_excluded_employee(emp)]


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
	shift = frappe.db.get_value(
		"Shift Assignment",
		{"employee": employee, "docstatus": 1, "start_date": ["<=", date]},
		"shift_type",
		order_by="start_date desc",
	)
	return shift or frappe.db.get_value("Employee", employee, "default_shift")


def _shift_start_limit(shift: str, date: str) -> datetime | None:
	"""Shift start (plus late-entry grace) for the date, or None."""
	if not shift:
		return None
	details = frappe.db.get_value(
		"Shift Type",
		shift,
		["start_time", "enable_late_entry_marking", "late_entry_grace_period"],
		as_dict=True,
	)
	if not details or not details.start_time:
		return None
	start = datetime.combine(getdate(date), get_time(details.start_time))
	grace = (
		frappe.utils.cint(details.late_entry_grace_period)
		if frappe.utils.cint(details.enable_late_entry_marking)
		else 0
	)
	return start + timedelta(minutes=grace)


def _overtime_threshold_for(shift: str) -> int:
	per_shift = frappe.utils.cint(
		frappe.db.get_value("Shift Type", shift, "overtime_threshold_minutes")
	)
	if per_shift > 0:
		return per_shift
	return frappe.utils.cint(
		frappe.db.get_single_value("HR Settings", "overtime_threshold_minutes")
	) or 15


def _shift_window_for(shift: str, date: str) -> dict:
	"""Shift start/end on the date plus grace and overtime-threshold bands.

	Returns datetimes are naive wall-clock on `date`; overnight shifts
(end <= start) roll the end (and its bands) to the next day. Grace bands
only apply when the corresponding marking is enabled (mirrors
`_shift_start_limit` / manual-attendance grace flags); overtime starts at
shift end + the configured threshold (same rule as Overtime Request).
	"""
	if not shift:
		return {}
	details = frappe.db.get_value(
		"Shift Type",
		shift,
		[
			"start_time",
			"end_time",
			"enable_late_entry_marking",
			"late_entry_grace_period",
			"enable_early_exit_marking",
			"early_exit_grace_period",
		],
		as_dict=True,
	)
	if not details or not details.start_time or not details.end_time:
		return {}
	day = getdate(date)
	start_dt = datetime.combine(day, get_time(details.start_time))
	end_dt = datetime.combine(day, get_time(details.end_time))
	if end_dt <= start_dt:
		end_dt += timedelta(days=1)
	late_grace = (
		frappe.utils.cint(details.late_entry_grace_period)
		if frappe.utils.cint(details.enable_late_entry_marking)
		else 0
	)
	early_grace = (
		frappe.utils.cint(details.early_exit_grace_period)
		if frappe.utils.cint(details.enable_early_exit_marking)
		else 0
	)
	threshold = _overtime_threshold_for(shift)
	return {
		"shift": shift,
		"shift_start": str(start_dt),
		"shift_end": str(end_dt),
		"late_grace_end": str(start_dt + timedelta(minutes=late_grace)),
		"early_grace_start": str(end_dt - timedelta(minutes=early_grace)),
		"late_grace_minutes": late_grace,
		"early_grace_minutes": early_grace,
		"overtime_start": str(end_dt + timedelta(minutes=threshold)),
		"overtime_threshold_minutes": threshold,
	}


def _checkins_by_employee(date: str) -> dict[str, dict]:
	"""Live punches for the date, with first/last times and paired durations."""
	from datetime import datetime

	logs = frappe.get_list(
		"Employee Checkin",
		filters=[["time", "between", [f"{date} 00:00:00", f"{date} 23:59:59"]]],
		fields=["employee", "log_type", "time"],
		order_by="time asc",
		limit_page_length=0,
	)
	result: dict[str, dict] = {}
	for log in logs:
		row = result.setdefault(
			log.employee,
			{"sequence": [], "worked_mins": 0, "out_mins": 0, "sessions": 0},
		)
		log_type = (log.log_type or "").lower()
		ts = str(log.time)
		row[f"last_{log_type}"] = ts
		row.setdefault(f"first_{log_type}", ts)
		row["punches"] = row.get("punches", 0) + 1
		row["sequence"].append((log_type, ts))

	for row in result.values():
		seq = row.pop("sequence", [])
		last_in = None
		last_out = None
		row["pairs"] = []
		for log_type, ts in seq:
			try:
				moment = datetime.fromisoformat(ts)
			except ValueError:
				continue
			if log_type == "in":
				if last_out is not None:
					row["out_mins"] += max(0, int((moment - last_out).total_seconds() // 60))
					last_out = None
				last_in = moment
			elif log_type == "out":
				if last_in is not None:
					duration = max(0, int((moment - last_in).total_seconds() // 60))
					row["worked_mins"] += duration
					row["sessions"] += 1
					row["pairs"].append({"in_time": str(last_in), "out_time": ts, "worked_mins": duration})
					last_in = None
				last_out = moment
		# First check-in is the IN of the first real session (a superseded IN
		# followed by another IN before any OUT is not a session). Last checkout
		# is the latest OUT punch, shown only when the employee checked in.
		row["first_paired_in"] = (
			row["pairs"][0]["in_time"] if row["pairs"] else row.get("first_in")
		)
		row["last_paired_out"] = row.get("last_out") if row.get("first_in") else None
	return result


def _approved_leaves(from_date: str, to_date: str) -> list[dict]:
	return frappe.get_list(
		"Leave Application",
		filters={
			"docstatus": 1,
			"status": "Approved",
			"from_date": ["<=", to_date],
			"to_date": [">=", from_date],
		},
		fields=[
			"name",
			"employee",
			"employee_name",
			"leave_type",
			"from_date",
			"to_date",
			"total_leave_days",
		],
		order_by="from_date asc",
		limit_page_length=0,
	)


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
	_require_dashboard_access()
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
				"leave_type",
			],
			limit_page_length=0,
		)
	}
	checkins = _checkins_by_employee(date)
	leaves_today = _approved_leaves(date, date)
	leaves_next_week = _approved_leaves(
		str(add_days(getdate(date), 1)), str(add_days(getdate(date), 7))
	)

	rows = []
	counts = {status: 0 for status in ("Present", "Work From Home", "Half Day", "On Leave", "Absent")}
	late = early = 0
	shifts: dict[str, int] = {}

	now = frappe.utils.now_datetime()
	is_today = date == str(now.date())
	live_present = 0

	for emp in employees:
		att = attendance.get(emp.name)
		logs = checkins.get(emp.name, {})
		holiday = _holiday_for(emp.name, date)
		shift = (att and att.shift) or _shift_for(emp.name, date)
		if shift:
			shifts[shift] = shifts.get(shift, 0) + 1

		# Live data straight from the check-in table: the report stays
		# accurate while the day is still running and attendance has not
		# been marked yet.
		check_in = logs.get("first_in") or logs.get("last_in")
		check_out = logs.get("last_out")
		currently_in = bool(check_in and not check_out and is_today)
		live_hours = None
		if check_in:
			start = frappe.utils.get_datetime(check_in)
			end = (
				frappe.utils.get_datetime(check_out)
				if check_out
				else (now if is_today else None)
			)
			if end and end > start:
				live_hours = round((end - start).total_seconds() / 3600, 2)
		live = bool(att is None and check_in)

		# Late entry is counted live from the first IN punch against the
		# shift start (plus grace), unioned with the attendance flag.
		late_live = False
		if check_in:
			limit = _shift_start_limit(shift, date)
			if limit and frappe.utils.get_datetime(check_in) > limit:
				late_live = True
		is_late = late_live or bool(att and frappe.utils.cint(att.late_entry))

		status = att.status if att else ("Present" if live else (holiday or "Not Marked"))
		if att:
			if att.status in counts:
				counts[att.status] += 1
			early += frappe.utils.cint(att.early_exit)
		if is_late:
			late += 1
		if live:
			live_present += 1

		rows.append(
			{
				**emp,
				"attendance": att.name if att else None,
				"status": status,
				"leave_type": att.leave_type if att else None,
				"in_time": str(att.in_time) if att and att.in_time else None,
				"out_time": str(att.out_time) if att and att.out_time else None,
				"working_hours": att.working_hours if att else (live_hours or 0),
				"late_entry": bool(att and frappe.utils.cint(att.late_entry)),
				"late_live": late_live,
				"is_late": is_late,
				"early_exit": bool(att and frappe.utils.cint(att.early_exit)),
				"check_in": check_in,
				"check_out": check_out,
				"first_check_in": logs.get("first_paired_in"),
				"last_check_out": logs.get("last_paired_out"),
				"worked_mins": logs.get("worked_mins", 0),
				"out_mins": logs.get("out_mins", 0),
				"sessions": logs.get("sessions", 0),
				"last_in": logs.get("last_in"),
				"punches": logs.get("punches", 0),
				"live": live,
				"currently_in": currently_in,
				"live_hours": live_hours,
				"shift": shift,
				"holiday": holiday,
			}
		)

	# On leave today: attendance marks first, then approved leave applications.
	on_leave_today = [
		{
			"employee": row["name"],
			"employee_name": row["employee_name"],
			"leave_type": row.get("leave_type"),
			"leave_application": None,
			"source": "Attendance",
		}
		for row in rows
		if row["status"] == "On Leave"
	]
	seen = {item["employee"] for item in on_leave_today}
	for leave in leaves_today:
		if leave.employee not in seen:
			on_leave_today.append(
				{
					"employee": leave.employee,
					"employee_name": leave.employee_name,
					"leave_type": leave.leave_type,
					"leave_application": leave.name,
					"source": "Leave Application",
				}
			)
			seen.add(leave.employee)

	hours = [frappe.utils.flt(row["working_hours"]) for row in rows if row["working_hours"]]
	kpis = {
		"total_employees": len(employees),
		# Live punches count as present even before Attendance is marked.
		"present": counts["Present"] + counts["Work From Home"] + live_present,
		"half_day": counts["Half Day"],
		"on_leave": len(on_leave_today),
		"on_leave_next_week": len(leaves_next_week),
		"absent": counts["Absent"],
		"not_marked": sum(1 for row in rows if row["status"] == "Not Marked"),
		"late_entries": late,
		"early_exits": early,
		"pending_requests": len(_pending_requests()),
		"holidays": sum(1 for row in rows if row["holiday"]),
		# Live-from-checkin figures.
		"checked_in": sum(1 for row in rows if row["check_in"]),
		"currently_in": sum(1 for row in rows if row["currently_in"]),
		"live_present": live_present,
		"avg_working_hours": round(sum(hours) / len(hours), 1) if hours else 0,
	}

	return {
		"date": date,
		"employees": rows,
		"kpis": kpis,
		"requests": _pending_requests(),
		"on_leave_today": on_leave_today,
		"on_leave_next_week": leaves_next_week,
		"shifts": [{"shift": name, "count": count} for name, count in shifts.items()],
	}


def _leave_summary(employee: str, date: str) -> dict:
	try:
		from ds_hrms_changes.api.employee_drone_view import get_leave_allocation

		allocation = get_leave_allocation(employee, getdate(date))
	except Exception:
		allocation = {}
	total = sum(frappe.utils.flt(data.get("remaining_leaves")) for data in allocation.values())
	allocated = sum(frappe.utils.flt(data.get("total_leaves")) for data in allocation.values())
	taken = sum(frappe.utils.flt(data.get("leaves_taken")) for data in allocation.values())
	return {
		"total": round(total, 1),
		"allocated": round(allocated, 1),
		"taken": round(taken, 1),
		"by_type": {
			leave_type: frappe.utils.flt(data.get("remaining_leaves"))
			for leave_type, data in allocation.items()
		},
	}


@frappe.whitelist()
def get_all_employees_dashboard(
	date: str | None = None, sheet_month_offset: int | str = 0
) -> dict:
	"""All active employees with the selected date's state and leave balances."""
	_require_dashboard_access()
	date = str(getdate(date or nowdate()))
	if getdate(date) > getdate(nowdate()):
		frappe.throw(_("Date cannot be in the future"))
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
				"leave_type",
			],
			limit_page_length=0,
		)
	}
	checkins = _checkins_by_employee(date)
	leaves_today = {leave.employee: leave.leave_type for leave in _approved_leaves(date, date)}
	leaves_next_week = _approved_leaves(
		str(add_days(getdate(date), 1)), str(add_days(getdate(date), 7))
	)

	rows = []
	for emp in employees:
		att = attendance.get(emp.name)
		logs = checkins.get(emp.name, {})
		holiday = _holiday_for(emp.name, date)
		leave_type = (att and att.leave_type) or leaves_today.get(emp.name)
		shift_name = (att and att.shift) or _shift_for(emp.name, date)
		# Live marked state from Employee Checkin punches (biometric), so an
		# employee who has punched in counts as Present even before the
		# Attendance record is created/marked by the scheduler.
		first_in = logs.get("first_in")
		if att:
			status = att.status
		elif leave_type:
			status = "On Leave"
		elif first_in:
			status = "Present"
		else:
			status = holiday or "Not Marked"
		# Live late marking: first IN punch vs shift start + grace period.
		shift_limit = _shift_start_limit(shift_name, date) if first_in else None
		if first_in and shift_limit:
			try:
				late_entry = datetime.fromisoformat(first_in) > shift_limit
			except ValueError:
				late_entry = False
		elif first_in:
			late_entry = bool(att and frappe.utils.cint(att.late_entry))
		else:
			late_entry = False
		rows.append(
			{
				**emp,
				"attendance_status": status,
				"leave_type": leave_type,
				"holiday": holiday,
				"in_time": str(att.in_time) if att and att.in_time else None,
				"out_time": str(att.out_time) if att and att.out_time else None,
				"working_hours": att.working_hours if att else 0,
				"check_in": logs.get("last_in"),
				"check_out": logs.get("last_out"),
				"first_check_in": logs.get("first_paired_in"),
				"last_check_out": logs.get("last_paired_out"),
				"worked_mins": logs.get("worked_mins", 0),
				"out_mins": logs.get("out_mins", 0),
				"sessions": logs.get("sessions", 0),
				"late_entry": late_entry,
				"early_exit": bool(att and frappe.utils.cint(att.early_exit)),
				"shift": shift_name,
				"leave": _leave_summary(emp.name, date),
			}
		)

	active_names = {emp.name for emp in employees}
	on_leave_next_week = [
		{
			"name": leave.name,
			"employee": leave.employee,
			"employee_name": leave.employee_name,
			"leave_type": leave.leave_type,
			"from_date": str(leave.from_date),
			"to_date": str(leave.to_date),
			"total_leave_days": leave.total_leave_days,
		}
		for leave in leaves_next_week
		if leave.employee in active_names
	]

	# Monthly attendance sheet for the selected date's month: per employee,
	# per day status (Present / Leave / Half Day / Absent / Holiday / Weekly
	# Off / Not Marked), from Attendance + approved leave + live IN punches.
	base_month = getdate(date)
	sheet_index = (base_month.month - 1) + frappe.utils.cint(sheet_month_offset or 0)
	month_first = getdate(f"{base_month.year + sheet_index // 12}-{sheet_index % 12 + 1:02d}-01")
	month_last = calendar.monthrange(month_first.year, month_first.month)[1]
	month_end = month_first.replace(day=month_last)
	month_attendance = {
		(row.employee, str(row.attendance_date)): (row.status, row.leave_type)
		for row in frappe.get_list(
			"Attendance",
			filters={
				"docstatus": 1,
				"attendance_date": ["between", [str(month_first), str(month_end)]],
			},
			fields=["employee", "attendance_date", "status", "leave_type"],
			limit_page_length=0,
		)
	}
	month_leaves: dict[str, list] = {}
	for leave in _approved_leaves(str(month_first), str(month_end)):
		month_leaves.setdefault(leave.employee, []).append(
			(getdate(leave.from_date), getdate(leave.to_date), leave.leave_type)
		)
	month_in_days: dict[str, set] = {}
	for log in frappe.get_list(
		"Employee Checkin",
		filters=[
			["time", "between", [f"{month_first} 00:00:00", f"{month_end} 23:59:59"]],
			["log_type", "=", "IN"],
		],
		fields=["employee", "time"],
		limit_page_length=0,
	):
		month_in_days.setdefault(log.employee, set()).add(str(getdate(log.time)))

	def _sheet_cell(employee_name: str, day_date, holiday_map: dict):
		att = month_attendance.get((employee_name, str(day_date)))
		if att:
			status, att_leave_type = att
			if status in ("Present", "Work From Home"):
				return "Present", "P", "present"
			if status == "Half Day":
				return "Half Day", "HD", "half"
			if status == "On Leave":
				if att_leave_type and "comp" in att_leave_type.lower():
					return "Comp Off", "CO", "compoff"
				return "Leave", "L", "leave"
			if status == "Absent":
				return "Absent", "A", "absent"
			return status, status[:1].upper(), "absent"
		for leave_from, leave_to, leave_type in month_leaves.get(employee_name, []):
			if leave_from <= day_date <= leave_to:
				if leave_type and "comp" in leave_type.lower():
					return "Comp Off", "CO", "compoff"
				return "Leave", "L", "leave"
		if str(day_date) in month_in_days.get(employee_name, set()):
			return "Present", "P", "present"
		holiday = holiday_map.get(str(day_date))
		if holiday:
			return holiday, "WO" if holiday == "Weekly Off" else "H", "off"
		return "Not Marked", "", "none"

	sheet_rows = []
	for emp in employees:
		holiday_map = {}
		try:
			for holiday in (
				get_holiday_dates_between_range(
					emp.name,
					str(month_first),
					str(month_end),
					as_dict=True,
					raise_exception_for_holiday_list=False,
				)
				or []
			):
				holiday_map[str(getdate(holiday.holiday_date))] = (
					"Weekly Off" if frappe.utils.cint(holiday.weekly_off) else "Holiday"
				)
		except Exception:
			holiday_map = {}
		cells = []
		for day_num in range(1, month_last + 1):
			day_date = month_first.replace(day=day_num)
			cell_status, cell_code, cell_class = _sheet_cell(emp.name, day_date, holiday_map)
			cells.append(
				{"date": str(day_date), "status": cell_status, "code": cell_code, "class": cell_class}
			)
		sheet_rows.append(
			{"employee": emp.name, "employee_name": emp.employee_name, "cells": cells}
		)
	attendance_sheet = {
		"label": month_first.strftime("%B %Y"),
		"days": list(range(1, month_last + 1)),
		"rows": sheet_rows,
	}

	# Overall timing aggregates for the month (from Attendance records).
	month_timing_rows = frappe.get_list(
		"Attendance",
		filters={
			"docstatus": 1,
			"attendance_date": ["between", [str(month_first), date]],
		},
		fields=["in_time", "out_time", "late_entry", "early_exit"],
		limit_page_length=0,
	)

	def _avg_hhmm(values) -> str | None:
		seconds = []
		for value in values:
			try:
				seconds.append(value.hour * 3600 + value.minute * 60 + value.second)
			except Exception:
				continue
		if not seconds:
			return None
		avg = round(sum(seconds) / len(seconds))
		return f"{avg // 3600:02d}:{(avg % 3600) // 60:02d}"

	kpis = {
		"total_employees": len(rows),
		"present": sum(
			1 for row in rows if row["attendance_status"] in ("Present", "Work From Home")
		),
		"on_leave": sum(1 for row in rows if row["attendance_status"] == "On Leave"),
		"absent": sum(1 for row in rows if row["attendance_status"] == "Absent"),
		"not_marked": sum(1 for row in rows if row["attendance_status"] == "Not Marked"),
		"half_day": sum(1 for row in rows if row["attendance_status"] == "Half Day"),
		"late_entries": sum(1 for row in rows if row["late_entry"]),
		"early_exits": sum(1 for row in rows if row["early_exit"]),
		"departments": len({row["department"] for row in rows if row["department"]}),
		"avg_leave_balance": round(
			sum(row["leave"]["total"] for row in rows) / len(rows), 1
		) if rows else 0,
		"total_leave_allocated": round(sum(row["leave"].get("allocated", 0) for row in rows), 1),
		"total_leave_taken": round(sum(row["leave"].get("taken", 0) for row in rows), 1),
		"on_leave_next_week": len(on_leave_next_week),
		"pending_manual_requests": frappe.db.count(DOCTYPE, {"status": "Pending"}),
		"pending_leave_requests": frappe.db.count("Leave Application", {"status": "Open"}),
		"pending_overtime_requests": frappe.db.count("Overtime Request", {"hr_decision": "Pending"}),
		"attendance_marked_month": frappe.db.count(
			"Attendance",
			[
				["docstatus", "=", 1],
				["attendance_date", "between", [str(getdate(date).replace(day=1)), date]],
			],
		),
		"present_days_month": frappe.db.count(
			"Attendance",
			[
				["docstatus", "=", 1],
				["attendance_date", "between", [str(getdate(date).replace(day=1)), date]],
				["status", "in", ["Present", "Work From Home", "Half Day"]],
			],
		),
		"approved_leave_applications": frappe.db.count("Leave Application", {"status": "Approved"}),
		"overtime_requests_total": frappe.db.count("Overtime Request"),
		"manual_requests_total": frappe.db.count(DOCTYPE),
		"late_entries_month": sum(frappe.utils.cint(r.late_entry) for r in month_timing_rows),
		"early_exits_month": sum(frappe.utils.cint(r.early_exit) for r in month_timing_rows),
		"avg_in_time_month": _avg_hhmm(r.in_time for r in month_timing_rows if r.in_time),
		"avg_out_time_month": _avg_hhmm(r.out_time for r in month_timing_rows if r.out_time),
	}

	name_by_employee = {emp.name: emp.employee_name for emp in employees}
	shift_by_employee = {row["name"]: row.get("shift") for row in rows}
	shift_windows_cache: dict[str, dict] = {}

	def _window_for(employee_name: str) -> dict:
		shift_name = shift_by_employee.get(employee_name)
		if not shift_name:
			return {}
		if shift_name not in shift_windows_cache:
			shift_windows_cache[shift_name] = _shift_window_for(shift_name, date)
		return shift_windows_cache[shift_name]

	today_timeline = [
		{
			"employee": log.employee,
			"employee_name": name_by_employee.get(log.employee, log.employee),
			"log_type": (log.log_type or "").upper(),
			"time": str(log.time),
			"shift_window": _window_for(log.employee),
		}
		for log in frappe.get_list(
			"Employee Checkin",
			filters=[["time", "between", [f"{date} 00:00:00", f"{date} 23:59:59"]]],
			fields=["employee", "log_type", "time"],
			order_by="time asc",
			limit_page_length=0,
		)
		if log.employee in active_names
	]

	return {
		"date": date,
		"employees": rows,
		"kpis": kpis,
		"on_leave_next_week_employees": on_leave_next_week,
		"attendance_sheet": attendance_sheet,
		"today_timeline": today_timeline,
	}


@frappe.whitelist()
def update_request_status(name: str, action: str) -> dict:
	"""HR or the employee's manager approves/rejects a pending request."""
	_require_dashboard_access()
	from ds_hrms_changes.permissions import MANAGER_ROLE, allowed_employees, employee_for_user

	doc = frappe.get_doc(DOCTYPE, name)
	roles = set(frappe.get_roles())
	allowed = allowed_employees()
	can_action = bool(roles & {"HR Manager", "HR User", "System Manager"}) or bool(
		MANAGER_ROLE in roles and allowed and doc.employee in allowed and doc.employee != employee_for_user()
	)
	if not can_action:
		frappe.throw(_("Only HR or the employee's manager can action this request"), frappe.PermissionError)
	if doc.docstatus != 0:
		frappe.throw(_("Only pending requests can be actioned"))
	if action == "approve":
		doc.submit()
	elif action == "reject":
		frappe.db.set_value(DOCTYPE, name, {"docstatus": 2, "status": "Rejected"})
	else:
		frappe.throw(_("Unknown action"))
	return {"status": frappe.db.get_value(DOCTYPE, name, "status")}

@frappe.whitelist()
def get_employee_time_tracking(
	employee: str,
	date: str | None = None,
	week_offset: int | str = 0,
	month_offset: int | str = 0,
) -> dict:
	"""Individual employee view: daily summary, weekly timesheet and monthly calendar."""
	if not frappe.db.exists("Employee", employee):
		frappe.throw(_("Employee not found"))
	_require_employee_access(employee)
	date = str(getdate(date or nowdate()))
	d = getdate(date)
	week_start = d - timedelta(days=d.weekday()) + timedelta(weeks=frappe.utils.cint(week_offset))
	month_index = (d.month - 1) + frappe.utils.cint(month_offset)
	month_year = d.year + month_index // 12
	month_num = month_index % 12 + 1
	month_first = getdate(f"{month_year}-{month_num:02d}-01")
	month_last = calendar.monthrange(month_year, month_num)[1]
	month_end = month_first.replace(day=month_last)
	# Load the full years touched so charts can be aggregated monthly,
	# quarterly and yearly without extra round trips.
	years = sorted({d.year, month_year, week_start.year, (week_start + timedelta(days=6)).year})
	range_start = f"{years[0]}-01-01"
	range_end = f"{years[-1]}-12-31"

	emp = frappe.get_doc("Employee", employee)
	attendance = {
		str(row.attendance_date): row
		for row in frappe.get_list(
			"Attendance",
			filters={
				"employee": employee,
				"attendance_date": ["between", [range_start, range_end]],
				"docstatus": 1,
			},
			fields=[
				"attendance_date", "status", "in_time", "out_time",
				"late_entry", "early_exit", "leave_type", "working_hours",
			],
			limit_page_length=0,
		)
	}
	checkins: dict[str, list] = {}
	for log in frappe.get_list(
		"Employee Checkin",
		filters={
			"employee": employee,
			"time": ["between", [f"{range_start} 00:00:00", f"{range_end} 23:59:59"]],
		},
		fields=["time", "log_type"],
		order_by="time asc",
		limit_page_length=0,
	):
		key = str(getdate(log.time))
		checkins.setdefault(key, []).append(((log.log_type or "").lower(), str(log.time)))

	leaves: set[str] = set()
	for leave in _approved_leaves(range_start, range_end):
		if leave.employee != employee:
			continue
		cur = getdate(leave.from_date)
		end = getdate(leave.to_date)
		while cur <= end:
			leaves.add(str(cur))
			cur = add_days(cur, 1)

	holidays: dict[str, str] = {}
	try:
		for row in get_holiday_dates_between_range(
			employee, range_start, range_end, as_dict=True, raise_exception_for_holiday_list=False
		) or []:
			holidays[str(getdate(row.holiday_date))] = (
				"Weekly Off" if frappe.utils.cint(row.weekly_off) else "Holiday"
			)
	except Exception:
		pass

	today = str(nowdate())
	shift_limits: dict[str, int | None] = {}

	def shift_limit_seconds(day_str: str) -> int | None:
		key = emp.default_shift
		if key not in shift_limits:
			limit = _shift_start_limit(key, day_str)
			shift_limits[key] = (
				limit.hour * 3600 + limit.minute * 60 + limit.second if limit else None
			)
		return shift_limits[key]

	def summarize(day_str: str) -> dict:
		att = attendance.get(day_str)
		seq = checkins.get(day_str, [])
		first_in = next((ts for kind, ts in seq if kind == "in"), None)
		last_out = next((ts for kind, ts in reversed(seq) if kind == "out"), None)
		worked_mins = sessions = out_mins = 0
		last_in = last_out_seen = None
		pairs = []
		for kind, ts in seq:
			try:
				moment = datetime.fromisoformat(ts)
			except ValueError:
				continue
			if kind == "in":
				if last_out_seen is not None:
					out_mins += max(0, int((moment - last_out_seen).total_seconds() // 60))
					last_out_seen = None
				last_in = moment
			elif kind == "out":
				if last_in is not None:
					duration = max(0, int((moment - last_in).total_seconds() // 60))
					worked_mins += duration
					sessions += 1
					pairs.append({"in_time": str(last_in), "out_time": ts, "worked_mins": duration})
					last_in = None
				last_out_seen = moment
		# A check-in without a checkout is still shown as a pending session.
		if last_in is not None:
			pairs.append({"in_time": str(last_in), "out_time": None, "worked_mins": 0, "pending": True})
		first_valid_in = pairs[0]["in_time"] if pairs else None
		last_checkout = last_out if first_in else None
		status = (
			att.status if att
			else ("Present" if first_in else (holidays.get(day_str) or ("On Leave" if day_str in leaves else "Not Marked")))
		)
		late_live = False
		if first_in:
			limit = shift_limit_seconds(day_str)
			if limit is not None:
				in_time = datetime.fromisoformat(first_in)
				if in_time.hour * 3600 + in_time.minute * 60 + in_time.second > limit:
					late_live = True
		return {
			"date": day_str,
			"status": status,
			"leave_type": (att.leave_type if att and att.leave_type else None),
			"first_in": first_valid_in or first_in,
			"last_out": last_checkout,
			"worked_mins": worked_mins,
			"sessions": sessions,
			"out_mins": out_mins,
			"pairs": pairs,
			"late": bool((att and frappe.utils.cint(att.late_entry)) or late_live),
			"early": bool(att and frappe.utils.cint(att.early_exit)),
			"is_today": day_str == today,
		}

	all_days = {
		str(getdate(range_start) + timedelta(days=i)): summarize(str(getdate(range_start) + timedelta(days=i)))
		for i in range((getdate(range_end) - getdate(range_start)).days + 1)
	}
	day = all_days[date]
	week = [all_days[str(week_start + timedelta(days=i))] for i in range(7)]

	def aggregate(label: str, start, end, buckets: list) -> dict:
		days = [all_days[str(start + timedelta(days=i))] for i in range((end - start).days + 1)]
		counts: dict[str, int] = {}
		for row in days:
			counts[row["status"]] = counts.get(row["status"], 0) + 1
		mix = [
			{"label": key, "value": value}
			for key, value in sorted(counts.items(), key=lambda item: -item[1])
			if key not in ("Holiday", "Weekly Off", "Not Marked")
		]
		other = sum(1 for row in days if row["status"] in ("Holiday", "Weekly Off", "Not Marked"))
		if other:
			mix.append({"label": "Other", "value": other})
		series = []
		for b_label, b_start, b_end in buckets:
			bucket_days = [r for r in days if b_start <= getdate(r["date"]) <= b_end]
			total_worked = sum(r["worked_mins"] for r in bucket_days)
			present_days = sum(
				1
				for r in bucket_days
				if r["status"] in ("Present", "Work From Home", "Half Day") or r["first_in"]
			)
			series.append(
				{
					"label": b_label,
					"worked_mins": total_worked,
					"avg_worked_mins": round(total_worked / present_days) if present_days else 0,
					"days": present_days,
					"sessions": sum(r["sessions"] for r in bucket_days),
				}
			)
		return {
			"label": label,
			"worked_mins": sum(r["worked_mins"] for r in days),
			"sessions": sum(r["sessions"] for r in days),
			"out_mins": sum(r["out_mins"] for r in days),
			"present_days": sum(1 for r in days if r["status"] in ("Present", "Work From Home", "Half Day") or r["first_in"]),
			"late_days": sum(1 for r in days if r["late"]),
			"early_days": sum(1 for r in days if r["early"]),
			"mix": mix,
			"series": series,
		}

	month_buckets = []
	b_start = month_first
	week_no = 1
	while b_start <= month_end:
		b_end = min(b_start + timedelta(days=6), month_end)
		month_buckets.append((f"W{week_no}", b_start, b_end))
		b_start = b_end + timedelta(days=1)
		week_no += 1
	quarter_start = month_first.replace(month=((month_first.month - 1) // 3) * 3 + 1, day=1)
	q_last_month = quarter_start.month + 2
	quarter_end = getdate(
		f"{quarter_start.year}-{q_last_month:02d}-{calendar.monthrange(quarter_start.year, q_last_month)[1]:02d}"
	)
	quarter_buckets = []
	for offset in range(3):
		qm = quarter_start.month + offset
		qy = quarter_start.year + (qm - 1) // 12
		qm = (qm - 1) % 12 + 1
		q_start = getdate(f"{qy}-{qm:02d}-01")
		q_end = q_start.replace(day=calendar.monthrange(qy, qm)[1])
		quarter_buckets.append((q_start.strftime("%b"), q_start, q_end))
	year_buckets = []
	for m in range(1, 13):
		y_start = getdate(f"{month_year}-{m:02d}-01")
		y_end = y_start.replace(day=calendar.monthrange(month_year, m)[1])
		year_buckets.append((y_start.strftime("%b"), y_start, y_end))
	analytics = {
		"month": aggregate(month_first.strftime("%B %Y"), month_first, month_end, month_buckets),
		"quarter": aggregate(f"Q{((month_first.month - 1) // 3) + 1} {quarter_start.year}", quarter_start, quarter_end, quarter_buckets),
		"year": aggregate(str(month_year), getdate(f"{month_year}-01-01"), getdate(f"{month_year}-12-31"), year_buckets),
	}
	week_totals = {
		"worked_mins": sum(row["worked_mins"] for row in week),
		"sessions": sum(row["sessions"] for row in week),
		"out_mins": sum(row["out_mins"] for row in week),
		"present_days": sum(1 for row in week if row["status"] in ("Present", "Work From Home", "Half Day") or row["first_in"]),
		"target_mins": 480 * 5,
	}
	month_cells = [{"empty": True} for _ in range(month_first.weekday())]
	for day_num in range(1, month_last + 1):
		cell = all_days[str(month_first.replace(day=day_num))]
		cell["day"] = day_num
		month_cells.append(cell)

	return {
		"date": date,
		"profile": {
			"name": emp.name,
			"employee_name": emp.employee_name,
			"image": emp.image,
			"designation": emp.designation,
			"department": emp.department,
			"shift": emp.default_shift,
		},
		"day": day,
		"week": week,
		"week_start": str(week_start),
		"week_end": str(week_start + timedelta(days=6)),
		"week_totals": week_totals,
		"month": {
			"label": month_first.strftime("%B %Y"),
			"year": month_year,
			"month": month_num,
			"cells": month_cells,
		},
		"analytics": analytics,
	}
