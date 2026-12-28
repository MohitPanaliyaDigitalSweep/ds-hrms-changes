# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""Manual attendance correction requests with a monthly quota.

An employee may submit a limited number of these per month (configurable in HR
Settings). HR approves by submitting, and can exempt an individual request from
the quota with the "Override Monthly Limit" checkbox.
"""

from datetime import datetime, time, timedelta

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import (
	cint,
	flt,
	get_first_day,
	get_last_day,
	get_time,
	getdate,
	nowdate,
)

HR_ROLES = {"HR Manager", "HR User", "System Manager"}


def _is_hr(user=None) -> bool:
	return bool(HR_ROLES & set(frappe.get_roles(user or frappe.session.user)))


def _allowed_employees(user=None):
	from ds_hrms_changes.permissions import allowed_employees

	return allowed_employees(user or frappe.session.user)


def get_permission_query_conditions(user=None) -> str:
	"""Employees see their own requests, managers their tree's, HR all."""
	allowed = _allowed_employees(user)
	if allowed is None:
		return ""
	if not allowed:
		return "1=0"
	names = ", ".join(frappe.db.escape(name) for name in sorted(allowed))
	return f"`tabManual Attendance CheckIn Request`.employee IN ({names})"


def has_permission(doc, user=None, permission_type=None) -> bool:
	allowed = _allowed_employees(user)
	return True if allowed is None else bool(doc.employee and doc.employee in allowed)


def get_quota(employee: str, on_date=None, exclude_name: str | None = None) -> dict:
	"""Used / remaining manual requests for the employee's calendar month.

	Only approved (submitted) requests consume a chance. Drafts, rejected and
	cancelled requests, deleted records and HR-overridden requests never
	consume one, so rejecting or deleting a request frees the quota at once.
	"""
	on_date = getdate(on_date or nowdate())
	limit = cint(frappe.db.get_single_value("HR Settings", "manual_attendance_request_limit"))
	limit = limit if limit > 0 else 3
	filters = [
		["employee", "=", employee],
		["date", "between", [get_first_day(on_date), get_last_day(on_date)]],
		["docstatus", "=", 1],
		["status", "not in", ["Rejected", "Cancelled"]],
		["override_monthly_limit", "=", 0],
	]
	if exclude_name:
		filters.append(["name", "!=", exclude_name])
	used = cint(frappe.db.count("Manual Attendance CheckIn Request", filters=filters))
	return {"limit": limit, "used": used, "remaining": max(0, limit - used)}


class ManualAttendanceCheckInRequest(Document):
	def validate(self):
		self.validate_employee()
		self.validate_date()
		self.validate_times()
		self.validate_override_permission()
		self.validate_monthly_quota()

	def validate_employee(self):
		status = frappe.db.get_value("Employee", self.employee, "status")
		if not status:
			frappe.throw(_("Employee {0} does not exist").format(self.employee))
		if status != "Active":
			frappe.throw(_("Only active employees can raise a manual attendance request"))

	def validate_date(self):
		date = getdate(self.date)
		if date > getdate(nowdate()):
			frappe.throw(_("Attendance date cannot be in the future"))
		joining = frappe.db.get_value("Employee", self.employee, "date_of_joining")
		if joining and date < getdate(joining):
			frappe.throw(_("Attendance date is before the employee's joining date"))

	def validate_times(self):
		if not self.check_in or not self.check_out:
			frappe.throw(_("Check In and Check Out are required"))
		check_in = self._on_date(self.check_in)
		check_out = self._on_date(self.check_out)
		if check_out <= check_in:
			frappe.throw(_("Check Out must be after Check In"))

	def validate_override_permission(self):
		# HR may exempt any single request from the quota at any time, even
		# while the employee is still within the monthly limit.
		if not self.override_monthly_limit:
			return
		if not _is_hr():
			frappe.throw(
				_("Only HR users can override the monthly request limit"),
				frappe.PermissionError,
			)

	def validate_monthly_quota(self):
		if self.override_monthly_limit:
			return
		quota = get_quota(self.employee, self.date, exclude_name=self.name)
		if quota["used"] >= quota["limit"]:
			frappe.throw(
				_(
					"Only {0} manual attendance requests are allowed per month. "
					"{1} have already been used. Ask HR to override the limit if needed."
				).format(quota["limit"], quota["used"])
			)

	def _on_date(self, value) -> datetime:
		if isinstance(value, time):
			t = value
		else:
			t = datetime.strptime(str(value)[:8], "%H:%M:%S").time()
		return datetime.combine(getdate(self.date), t)

	def get_grace_flags(self) -> tuple[int, int]:
		"""Apply the Shift Type grace periods to the submitted timings."""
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
			limit = self._on_date(shift.start_time) + timedelta(
				minutes=cint(shift.late_entry_grace_period)
			)
			late = int(self._on_date(self.check_in) > limit)
		if shift.enable_early_exit_marking and shift.end_time:
			limit = self._on_date(shift.end_time) - timedelta(
				minutes=cint(shift.early_exit_grace_period)
			)
			early = int(self._on_date(self.check_out) < limit)
		return late, early

	def on_submit(self):
		self.db_set("status", "Approved")
		self.apply_to_attendance()

	def on_cancel(self):
		self.db_set("status", "Cancelled")
		self.revert_attendance()

	def apply_to_attendance(self):
		in_time = self._on_date(self.check_in)
		out_time = self._on_date(self.check_out)
		working_hours = round((out_time - in_time).total_seconds() / 3600, 2)
		late, early = self.get_grace_flags()

		values = {
			"in_time": in_time,
			"out_time": out_time,
			"working_hours": working_hours,
			"status": "Present",
			"late_entry": late,
			"early_exit": early,
		}

		attendance = frappe.db.get_value(
			"Attendance",
			{
				"employee": self.employee,
				"attendance_date": self.date,
				"docstatus": ["<", 2],
			},
		)
		if attendance:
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
			return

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
				"status": self.previous_status,
			},
		)
