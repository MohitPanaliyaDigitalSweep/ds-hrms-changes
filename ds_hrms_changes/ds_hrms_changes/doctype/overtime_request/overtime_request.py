# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""Overtime requests with an HR-set threshold and justification decision."""

from datetime import datetime, time, timedelta

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.model.document import Document
from frappe.utils import (
	cint,
	flt,
	get_datetime,
	get_first_day,
	get_last_day,
	getdate,
	nowdate,
)

DECISIONS = ("Justified", "Partially Justified", "Not Justified")
HR_ROLES = {"HR Manager", "HR User", "System Manager"}

EMPLOYEE_CUSTOM_FIELDS = {
	"Employee": [
		{
			"fieldname": "overtime_performance_section",
			"fieldtype": "Section Break",
			"insert_after": "status",
			"label": "Overtime Performance",
		},
		{
			"fieldname": "overtime_justified_minutes",
			"fieldtype": "Int",
			"insert_after": "overtime_performance_section",
			"label": "Justified Overtime Minutes",
			"read_only": 1,
		},
		{
			"fieldname": "overtime_partially_justified_minutes",
			"fieldtype": "Int",
			"insert_after": "overtime_justified_minutes",
			"label": "Partially Justified Overtime Minutes",
			"read_only": 1,
		},
		{
			"fieldname": "overtime_not_justified_minutes",
			"fieldtype": "Int",
			"insert_after": "overtime_partially_justified_minutes",
			"label": "Not Justified Overtime Minutes",
			"read_only": 1,
		},
		{
			"fieldname": "overtime_requests_count",
			"fieldtype": "Int",
			"insert_after": "overtime_not_justified_minutes",
			"label": "Overtime Requests",
			"read_only": 1,
		},
		{
			"fieldname": "overtime_performance_score",
			"fieldtype": "Float",
			"insert_after": "overtime_requests_count",
			"label": "Overtime Performance Score",
			"read_only": 1,
		},
	]
}


def create_employee_custom_fields() -> None:
	"""Idempotent; called from after_migrate."""
	create_custom_fields(EMPLOYEE_CUSTOM_FIELDS, ignore_validate=True)


def _is_hr(user=None) -> bool:
	return bool(HR_ROLES & set(frappe.get_roles(user or frappe.session.user)))


def get_permission_query_conditions(user=None) -> str:
	user = user or frappe.session.user
	if _is_hr(user):
		return ""
	employee = frappe.db.get_value("Employee", {"user_id": user})
	if not employee:
		return "1=0"
	return f"`tabOvertime Request`.employee = {frappe.db.escape(employee)}"


def has_permission(doc, user=None, permission_type=None) -> bool:
	user = user or frappe.session.user
	if _is_hr(user):
		return True
	employee = frappe.db.get_value("Employee", {"user_id": user})
	return bool(employee and doc.employee == employee)


def get_threshold(shift: str) -> int:
	per_shift = cint(frappe.db.get_value("Shift Type", shift, "overtime_threshold_minutes"))
	if per_shift > 0:
		return per_shift
	return cint(
		frappe.db.get_single_value("HR Settings", "overtime_threshold_minutes")
	) or 15


def _same_value(a, b) -> bool:
	"""Compare a form-submitted value with the stored one.

	The desk sends JSON strings ("2026-12-09", "22:00:00") while the database
	returns date/timedelta objects, so a plain != would report every Date and
	Time field as changed and block employees from saving the Reason.
	"""
	if a == b:
		return True

	def norm(value):
		if value is None or value == "":
			return ""
		if isinstance(value, timedelta):
			return str(value)
		if isinstance(value, datetime):
			return value.strftime("%Y-%m-%d %H:%M:%S")
		return str(value)

	na, nb = norm(a), norm(b)
	if na == nb:
		return True
	# A plain date ("2026-12-09") versus a midnight datetime for the same day.
	short, long = (na, nb) if len(na) <= len(nb) else (nb, na)
	return len(short) == 10 and long.startswith(short) and long[10:] in ("", " 00:00:00")


def _on_date(value, date) -> datetime:
	if isinstance(value, time):
		t = value
	else:
		t = datetime.strptime(str(value)[:8], "%H:%M:%S").time()
	return datetime.combine(getdate(date), t)


def rebuild_performance(employee: str, year: int, month: int) -> None:
	"""Recompute the employee's month record and running Employee fields."""
	requests = frappe.get_all(
		"Overtime Request",
		filters=[
			["employee", "=", employee],
			["docstatus", "=", 1],
			["date", "between", [get_first_day(f"{year}-{month:02d}-01"), get_last_day(f"{year}-{month:02d}-01")]],
		],
		fields=["overtime_minutes", "hr_decision"],
	)

	totals = {decision: {"minutes": 0, "count": 0} for decision in DECISIONS}
	total_minutes = 0
	for request in requests:
		minutes = cint(request.overtime_minutes)
		total_minutes += minutes
		if request.hr_decision in totals:
			totals[request.hr_decision]["minutes"] += minutes
			totals[request.hr_decision]["count"] += 1

	score = round(
		totals["Justified"]["minutes"] + totals["Partially Justified"]["minutes"] * 0.5, 2
	)
	name = f"PERF-{employee}-{year}-{month}"
	record = frappe.db.exists("Employee Performance Record", name)
	values = {
		"employee": employee,
		"year": year,
		"month": month,
		"total_overtime_minutes": total_minutes,
		"justified_minutes": totals["Justified"]["minutes"],
		"justified_count": totals["Justified"]["count"],
		"partially_justified_minutes": totals["Partially Justified"]["minutes"],
		"partially_justified_count": totals["Partially Justified"]["count"],
		"not_justified_minutes": totals["Not Justified"]["minutes"],
		"not_justified_count": totals["Not Justified"]["count"],
		"overall_score": score,
	}
	if record:
		doc = frappe.get_doc("Employee Performance Record", name)
	else:
		doc = frappe.new_doc("Employee Performance Record")
	doc.update(values)
	doc.save(ignore_permissions=True)

	frappe.db.set_value(
		"Employee",
		employee,
		{
			"overtime_justified_minutes": values["justified_minutes"],
			"overtime_partially_justified_minutes": values["partially_justified_minutes"],
			"overtime_not_justified_minutes": values["not_justified_minutes"],
			"overtime_requests_count": len(requests),
			"overtime_performance_score": score,
		},
	)


class OvertimeRequest(Document):
	def validate(self):
		self.validate_employee_edits()
		self.calculate_overtime()
		self.validate_submission_requirements()
		self.validate_decision_permissions()
		self.validate_duplicate()

	def validate_employee_edits(self):
		"""Employees may only fill in the Reason on their own request."""
		if _is_hr() or self.is_new():
			return
		before = self.get_doc_before_save()
		if not before:
			return
		# Computed fields are rewritten server-side on every validate.
		computed = {"shift_end", "threshold_minutes", "overtime_minutes"}
		for field in self.meta.fields:
			if field.fieldtype in ("Section Break", "Column Break", "Tab Break", "Table"):
				continue
			name = field.fieldname
			if name in computed or name == "reason":
				continue
			if not _same_value(self.get(name), before.get(name)):
				frappe.throw(
					_("Employees can only edit the Reason field on an overtime request"),
					frappe.PermissionError,
				)

	def calculate_overtime(self):
		if not self.shift:
			frappe.throw(_("Select the shift for which overtime is claimed"))
		shift_end = frappe.db.get_value("Shift Type", self.shift, "end_time")
		if not shift_end:
			frappe.throw(_("Shift {0} has no end time configured").format(self.shift))

		self.shift_end = shift_end
		self.threshold_minutes = get_threshold(self.shift)
		if self.flags.get("precomputed_overtime_minutes") is not None:
			# Auto-created from a check-in whose checkout may fall on the next
			# calendar day (overnight/forgotten checkout): minutes were computed
			# against the actual shift-instance end, and the Time field alone
			# cannot reproduce that here.
			self.overtime_minutes = cint(self.flags.precomputed_overtime_minutes)
			return
		end = _on_date(shift_end, self.date)
		check_out = _on_date(self.check_out, self.date)
		if check_out <= end:
			frappe.throw(_("Check out must be after the shift end time"))

		extra_minutes = int((check_out - end).total_seconds() // 60)
		self.overtime_minutes = max(0, extra_minutes - self.threshold_minutes)
		if self.overtime_minutes <= 0:
			frappe.throw(
				_(
					"No overtime to claim. Shift ends at {0} and the threshold is {1} minutes."
				).format(shift_end, self.threshold_minutes)
			)

	def validate_submission_requirements(self):
		# Reason (employee) and HR Remarks (HR) are mandatory: at HR submission
		# always, and on any HR save that carries a decision. There is no
		# separate status field - draft vs submitted is docstatus, and the
		# decision lives in hr_decision.
		if self.docstatus == 1:
			if not (self.reason or "").strip():
				frappe.throw(_("Reason is mandatory before HR can submit the overtime request"))
			if not (self.hr_remarks or "").strip():
				frappe.throw(_("HR Remarks are mandatory before HR can submit the overtime request"))
			return
		if _is_hr() and self.docstatus == 0 and self.hr_decision != "Pending":
			if not (self.reason or "").strip():
				frappe.throw(_("Reason is mandatory before HR can set a decision on the overtime request"))
			if not (self.hr_remarks or "").strip():
				frappe.throw(_("HR Remarks are mandatory before HR can set a decision on the overtime request"))

	def validate_decision_permissions(self):
		if _is_hr():
			return
		# Employees may save their Reason on a request whose decision HR has
		# already set; they just may not change the decision themselves.
		if self.is_new():
			if self.hr_decision != "Pending":
				frappe.throw(_("Only HR can set the HR Decision"), frappe.PermissionError)
			return
		before = self.get_doc_before_save()
		if before and self.hr_decision != before.hr_decision:
			frappe.throw(_("Only HR can set the HR Decision"), frappe.PermissionError)

	def validate_duplicate(self):
		# Only submitted requests must be unique per employee/date. Drafts are
		# free to exist (and to amend an approved request) until submission.
		if self.docstatus != 1:
			return
		duplicate = frappe.db.exists(
			"Overtime Request",
			{
				"employee": self.employee,
				"date": self.date,
				"docstatus": 1,
				"name": ["!=", self.name or ""],
			},
		)
		if duplicate:
			frappe.throw(_("An approved overtime request already exists for {0}").format(self.date))

	def on_submit(self):
		if self.hr_decision not in DECISIONS:
			frappe.throw(_("HR must set a decision before approving the request"))
		# Manual requests (auto-created ones already applied attendance at
		# creation): a late checkout that HR approves marks the day Present.
		if not self.attendance:
			self.apply_attendance(_on_date(self.check_out, self.date))
		date = getdate(self.date)
		rebuild_performance(self.employee, date.year, date.month)

	def on_cancel(self):
		self.revert_attendance()
		date = getdate(self.date)
		rebuild_performance(self.employee, date.year, date.month)

	def apply_attendance(self, checkout_dt):
		"""Mark the overtime day Present with the real in/out times.

		Late checkouts fall outside the shift window (Off Shift in HRMS), so
		stock auto-attendance leaves the day Absent even though the employee
		worked. Fix the day up here; previous values are kept for revert.
		"""
		if self.attendance:
			return
		shift_start_dt = _on_date(
			frappe.db.get_value("Shift Type", self.shift, "start_time"), self.date
		)
		in_dt = frappe.db.get_value(
			"Employee Checkin",
			{"employee": self.employee, "log_type": "IN", "time": ["between", [shift_start_dt.date(), checkout_dt.date()]]},
			"time",
			order_by="time asc",
		)
		in_dt = _as_datetime(in_dt, self.date) or shift_start_dt
		working_hours = round(max(0.0, (checkout_dt - in_dt).total_seconds() / 3600), 2)
		late, early = self.get_grace_flags_for(in_dt, checkout_dt)
		values = {
			"in_time": in_dt,
			"out_time": checkout_dt,
			"working_hours": working_hours,
			"status": "Present",
			"late_entry": late,
			"early_exit": early,
		}

		attendance = frappe.db.get_value(
			"Attendance",
			{"employee": self.employee, "attendance_date": self.date, "docstatus": ["<", 2]},
		)
		if attendance:
			previous_status = frappe.db.get_value("Attendance", attendance, "status")
			if previous_status == "On Leave":
				return
			previous = frappe.db.get_value(
				"Attendance",
				attendance,
				["in_time", "out_time", "working_hours", "status"],
				as_dict=True,
			)
			self.db_set(
				{
					"attendance": attendance,
					"created_attendance": 0,
					"previous_in_time": previous.in_time,
					"previous_out_time": previous.out_time,
					"previous_working_hours": previous.working_hours,
					"previous_status": previous.status,
				}
			)
			frappe.db.set_value("Attendance", attendance, values)
		else:
			doc = frappe.new_doc("Attendance")
			doc.update(
				{
					"employee": self.employee,
					"attendance_date": self.date,
					"company": self.company,
					"shift": self.shift,
					"status": "Present",
					**values,
				}
			)
			doc.insert(ignore_permissions=True)
			doc.submit()
			self.db_set({"attendance": doc.name, "created_attendance": 1})

		if self.employee_checkin:
			frappe.db.set_value("Employee Checkin", self.employee_checkin, "attendance", self.attendance)

	def get_grace_flags_for(self, in_dt, out_dt):
		if not self.shift:
			return 0, 0
		shift = frappe.db.get_value(
			"Shift Type",
			self.shift,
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
		if not shift:
			return 0, 0
		late = early = 0
		if shift.enable_late_entry_marking and shift.start_time:
			limit = _on_date(shift.start_time, self.date) + timedelta(
				minutes=cint(shift.late_entry_grace_period)
			)
			late = int(in_dt > limit)
		if shift.enable_early_exit_marking and shift.end_time:
			limit = _on_date(shift.end_time, self.date) - timedelta(
				minutes=cint(shift.early_exit_grace_period)
			)
			early = int(out_dt < limit)
		return late, early

	def revert_attendance(self):
		if not self.attendance or not frappe.db.exists("Attendance", self.attendance):
			return
		if self.created_attendance:
			doc = frappe.get_doc("Attendance", self.attendance)
			if doc.docstatus == 1:
				doc.cancel()
			return
		frappe.db.set_value(
			"Attendance",
			self.attendance,
			{
				"in_time": self.previous_in_time,
				"out_time": self.previous_out_time,
				"working_hours": self.previous_working_hours,
				"status": self.previous_status or "Absent",
			},
		)


def _as_datetime(value, date) -> datetime | None:
	if not value:
		return None
	if isinstance(value, datetime):
		return value
	text = str(value)
	return get_datetime(text) if len(text) > 10 else _on_date(text, date)


def _to_time(value) -> time | None:
	if not value:
		return None
	if isinstance(value, time) and not isinstance(value, datetime):
		return value
	if isinstance(value, timedelta):
		seconds = int(value.total_seconds())
		return time(seconds // 3600, (seconds % 3600) // 60, seconds % 60)
	return get_time(value)


def _resolve_shift(employee, doc, checkout_dt):
	"""Return (shift_type, shift_end_datetime, shift_start_date) for a checkout.

	Late OUT punches are marked Off Shift by HRMS (shift/shift_end stay empty),
	so resolve the shift the same way HRMS does: from the check-in if set,
	else the active Shift Assignment, else the employee's default shift. The
	end datetime is for the shift instance that the checkout belongs to
	(handling overnight shifts and next-morning forgotten checkouts).
	Returns end=None when the checkout is still inside a shift instance.
	"""
	shift = doc.get("shift")
	if not shift:
		shift = frappe.db.get_value(
			"Shift Assignment",
			{
				"employee": employee,
				"docstatus": 1,
				"start_date": ["<=", checkout_dt.date()],
				"end_date": [">=", checkout_dt.date()],
			},
			"shift_type",
			order_by="start_date desc",
		)
	if not shift:
		# Assignments without an end date cover every later date.
		shift = frappe.db.get_value(
			"Shift Assignment",
			{
				"employee": employee,
				"docstatus": 1,
				"start_date": ["<=", checkout_dt.date()],
				"end_date": ["is", "not set"],
			},
			"shift_type",
			order_by="start_date desc",
		)
	if not shift:
		shift = frappe.db.get_value("Employee", employee, "default_shift")
	if not shift:
		return None, None, None

	start_time, end_time = frappe.db.get_value(
		"Shift Type", shift, ["start_time", "end_time"]
	)
	start_t, end_t = _to_time(start_time), _to_time(end_time)
	if not start_t or not end_t:
		return shift, None, None

	overnight = end_t <= start_t
	instances = []
	for delta in (-1, 0, 1):
		shift_date = checkout_dt.date() + timedelta(days=delta)
		start_dt = datetime.combine(shift_date, start_t)
		end_dt = datetime.combine(shift_date, end_t) + (
			timedelta(days=1) if overnight else timedelta()
		)
		instances.append((start_dt, end_dt, shift_date))

	# Checkout is still inside a shift instance (before its end): no overtime.
	if any(start <= checkout_dt <= end for start, end, _ in instances):
		return shift, None, None

	ended = [
		(end, shift_date)
		for start, end, shift_date in instances
		if end < checkout_dt and start <= checkout_dt
	]
	if not ended:
		return shift, None, None
	end_dt, shift_date = max(ended)
	return shift, end_dt, shift_date


def create_from_checkin(doc, method=None) -> None:
	"""Auto-create an overtime request for every OUT punch after shift end.

	Works for Off Shift punches too (late checkouts HRMS marks offshift with
	no shift): the shift is resolved from the active assignment or the
	employee's default shift, and minutes beyond the grace threshold are
	counted (0 while still within threshold).
	"""
	if (
		getattr(frappe.flags, "in_install", False)
		or getattr(frappe.flags, "in_migrate", False)
		or getattr(frappe.flags, "in_test", False)
	):
		return
	if doc.log_type != "OUT" or (doc.get("docstatus") or 0) == 2 or not doc.time:
		return

	employee = doc.employee
	if not employee:
		return
	date = getdate(doc.time)
	checkin_time = _as_datetime(doc.time, date)
	if not checkin_time:
		return

	# Every OUT punch after the shift-instance end creates a request, including
	# Off Shift punches (no shift/shift_end on the check-in) and checkouts
	# within the grace threshold (minutes then stay 0 until HR reviews).
	shift, end_dt, shift_date = _resolve_shift(employee, doc, checkin_time)
	if not shift or not end_dt:
		return

	extra_minutes = int((checkin_time - end_dt).total_seconds() // 60)
	if extra_minutes <= 0:
		return
	threshold = get_threshold(shift)
	overtime_minutes = max(0, extra_minutes - threshold)

	if frappe.db.exists(
		"Overtime Request", {"employee": employee, "date": shift_date, "docstatus": ["!=", 2]}
	):
		return

	user = frappe.db.get_value("Employee", employee, "user_id")
	request = frappe.new_doc("Overtime Request")
	request.update(
		{
			"employee": employee,
			"date": shift_date,
			"shift": shift,
			"check_out": checkin_time.strftime("%H:%M:%S"),
			"created_automatically": 1,
			"employee_checkin": doc.name,
			"owner": user or frappe.session.user,
		}
	)
	request.flags.precomputed_overtime_minutes = overtime_minutes
	request.insert(ignore_permissions=True)
	# The late checkout is outside the shift window, so stock auto-attendance
	# would leave the day Absent. Mark it Present from the real punches.
	request.apply_attendance(checkin_time)

	if user and user != "Guest":
		message = _(
			"Overtime of {0} minutes was recorded for {1}. Please add a reason in Overtime Request {2}."
		).format(overtime_minutes, shift_date, request.name)
		# The HRMS app reads PWA Notification, so create both the desk and app
		# notifications, each pointing straight at the overtime request.
		frappe.get_doc(
			{
				"doctype": "PWA Notification",
				"to_user": user,
				"from_user": frappe.session.user,
				"message": message,
				"reference_document_type": "Overtime Request",
				"reference_document_name": request.name,
			}
		).insert(ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"title": _("Overtime request needs your reason"),
				"description": message,
				"document_type": "Overtime Request",
				"document_name": request.name,
				"for_user": user,
				"from_user": frappe.session.user,
			}
		).insert(ignore_permissions=True)
		frappe.publish_realtime("msgprint", {"message": message, "indicator": "blue"}, user=user)


@frappe.whitelist()
def get_overtime_summary(employee: str, date: str | None = None) -> dict:
	"""Current month's overtime performance for the Drone View."""
	if not frappe.has_permission("Employee", "read", employee):
		frappe.throw(_("Not permitted to view this employee"), frappe.PermissionError)
	date = getdate(date or nowdate())
	name = f"PERF-{employee}-{date.year}-{date.month}"
	if not frappe.db.exists("Employee Performance Record", name):
		return {
			"total_minutes": 0,
			"justified_minutes": 0,
			"partially_justified_minutes": 0,
			"not_justified_minutes": 0,
			"overall_score": 0,
			"requests": 0,
		}
	record = frappe.get_doc("Employee Performance Record", name)
	return {
		"total_minutes": record.total_overtime_minutes,
		"justified_minutes": record.justified_minutes,
		"partially_justified_minutes": record.partially_justified_minutes,
		"not_justified_minutes": record.not_justified_minutes,
		"overall_score": record.overall_score,
		"requests": frappe.db.count(
			"Overtime Request",
			{
				"employee": employee,
				"docstatus": 1,
				"date": ["between", [get_first_day(date), get_last_day(date)]],
			},
		),
	}
