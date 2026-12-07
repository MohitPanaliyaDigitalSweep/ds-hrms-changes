# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Protocol helpers for the DigitalSweep ESP32 firmware v4.1.0."""

import json

import frappe
from frappe.utils import now_datetime

from hrms.hr.doctype.employee_checkin.employee_checkin import add_log_based_on_employee_field

BACKEND_VERSION = "4.1"
REQUIRED_FIRMWARE = "4.1.0"
MAX_ATTEMPTS = 3
DEVICE = "Biometric Device"
COMMAND = "Biometric Command"
MAPPING = "Biometric Fingerprint Mapping"
REQUEST = "Biometric Device Request"


def _device(device_id: str):
	return frappe.db.get_value(DEVICE, device_id, ["name", "capacity", "backend_version"], as_dict=True)


def _base(device_id: str) -> dict:
	return {
		"device_id": device_id,
		"backend_version": BACKEND_VERSION,
		"required_firmware": REQUIRED_FIRMWARE,
	}


def _mappings(device_id: str) -> list[dict]:
	return frappe.get_all(
		MAPPING,
		filters={"device": device_id, "active": 1},
		fields=["name", "slot_id", "employee", "employee_name", "finger"],
		order_by="slot_id asc",
	)


def heartbeat(device_id: str, ip_address=None, sensor=None, capacity=None, used_slots=None,
	wifi_rssi=None, firmware_version=None, busy=0):
	device = _device(device_id)
	if not device:
		frappe.get_doc(
			{
				"doctype": DEVICE,
				"device_name": device_id,
				"device_code": device_id,
				"is_active": 1,
				"sensor": sensor or "R307",
				"capacity": capacity or 0,
				"firmware_version": firmware_version,
			}
		).insert(ignore_permissions=True)
		device = _device(device_id)
	frappe.db.set_value(
		DEVICE,
		device.name,
		{
			"ip_address": ip_address,
			"sensor": sensor or "R307",
			"capacity": capacity or device.capacity,
			"used_slots": used_slots,
			"wifi_rssi": wifi_rssi,
			"firmware_version": firmware_version,
			"busy": busy,
			"last_sync_at": now_datetime(),
			"last_sync_status": "Online",
		},
	)
	out = _base(device_id)
	out.update({"success": True, "device_id": device_id, "used_slots": used_slots, "busy": busy})
	return out


def _pending_command(device_id: str):
	return frappe.db.get_value(
		COMMAND,
		{"device": device_id, "status": ["in", ["PENDING", "PROCESSING"]]},
		["name", "command_id", "action", "employee", "employee_name", "attendance_device_id",
		 "finger", "slot_id", "target_slots", "status"],
		as_dict=True,
	)


def command_payload(device_id: str, claim: bool = False) -> dict:
	device = _device(device_id)
	out = _base(device_id)
	if not device:
		out.update({"success": False, "error": "Device not registered"})
		return out
	mappings = _mappings(device_id)
	occupied = [m.slot_id for m in mappings]
	capacity = device.capacity or 0
	state = frappe.db.get_value(DEVICE, device_id, ["busy", "sync_required"], as_dict=True)
	out.update(
		{
			"success": True,
			"busy": bool(state.busy),
			"sync_required": bool(state.sync_required),
			"capacity": capacity,
			"used_slots": len(occupied),
			"mapping_count": len(mappings),
			"occupied_slots": occupied,
			"allocation_check": "PASSED" if len(occupied) == (frappe.db.get_value(DEVICE, device_id, "used_slots") or len(occupied)) else "FAILED",
			"max_attempts": MAX_ATTEMPTS,
		}
	)

	cmd = _pending_command(device_id)
	if not cmd:
		out.update({"command_available": False, "preview": False})
		return out

	if claim and cmd.status == "PENDING":
		frappe.db.set_value(COMMAND, cmd.name, "status", "PROCESSING")
		frappe.db.set_value(DEVICE, device_id, "last_command_id", cmd.command_id)
		frappe.db.commit()

	targets = [int(s) for s in (cmd.target_slots or "").split(",") if s.strip()]
	if not targets and cmd.action == "DELETE" and cmd.slot_id:
		targets = [cmd.slot_id]
	if cmd.action == "DELETE_ALL_EMPLOYEE":
		targets = occupied

	free_slot = next(
		(i for i in range(1, capacity) if i not in occupied), None
	) if capacity else None
	slot = cmd.slot_id if cmd.action != "REGISTER" else free_slot
	after = len(occupied) + 1 if cmd.action == "REGISTER" else len(occupied) - len(targets)

	out.update(
		{
			"command_available": True,
			"preview": not claim,
			"command_id": cmd.command_id,
			"status": "PROCESSING" if claim else cmd.status,
			"action": cmd.action,
			"employee_id": cmd.employee,
			"employee_name": cmd.employee_name,
			"attendance_device_id": cmd.attendance_device_id,
			"finger": cmd.finger,
			"slot_id": slot,
			"target_slots": targets,
			"expected_used_slots": len(occupied),
			"expected_used_slots_after": after,
		}
	)
	return out


def update_command(device_id: str, command_id: str, status: str, message: str, slot_id=None) -> dict:
	out = _base(device_id)
	cmd = frappe.db.get_value(COMMAND, {"command_id": command_id, "device": device_id}, "name")
	if not cmd:
		out.update({"success": False, "accepted": False, "error": "Unknown command"})
		return out
	frappe.db.set_value(
		COMMAND, cmd, {"status": status, "status_message": message}
	)
	if status in ("COMPLETED", "FAILED", "SYNC_REQUIRED"):
		employee = frappe.db.get_value(COMMAND, cmd, "employee")
		if status == "COMPLETED":
			if employee:
				_count = 1  # firmware reports the operation; mapping sync is done from UI/report
		frappe.db.set_value(DEVICE, device_id, "busy", 0)
	out.update(
		{
			"success": True,
			"accepted": True,
			"command_id": command_id,
			"status": status,
			"slot_id": slot_id or 0,
		}
	)
	return out


def attendance(device_id: str, slot_id: int) -> dict:
	out = _base(device_id)
	mapping = frappe.db.get_value(
		MAPPING,
		{"device": device_id, "slot_id": slot_id, "active": 1},
		["employee", "employee_name"],
		as_dict=True,
	)
	if not mapping:
		out.update({"success": False, "accepted": False, "error": "Slot not mapped", "slot_id": slot_id})
		return out

	last = frappe.get_all(
		"Employee Checkin",
		filters={"employee": mapping.employee},
		fields=["log_type", "time", "name"],
		order_by="time desc",
		limit=1,
	)
	now = now_datetime()
	if last:
		from frappe.utils import get_datetime
		delta = (now - get_datetime(last[0].time)).total_seconds()
		if 0 <= delta <= 60:
			out.update(
				{
					"success": True,
					"duplicate": True,
					"accepted": False,
					"employee_id": mapping.employee,
					"employee_name": mapping.employee_name,
					"log_type": last[0].log_type,
					"slot_id": slot_id,
				}
			)
			return out

	log_type = "OUT" if last and last[0].log_type == "IN" else "IN"
	# The device API user has no HRMS permissions; create the check-in with
	# application privileges after the device and slot have been validated.
	current_user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		doc = add_log_based_on_employee_field(
			employee_field_value=mapping.employee,
			timestamp=now,
			device_id=device_id,
			log_type=log_type,
			employee_fieldname="name",
		)
	finally:
		frappe.set_user(current_user)
	out.update(
		{
			"success": True,
			"accepted": True,
			"duplicate": False,
			"employee_id": mapping.employee,
			"employee_name": mapping.employee_name,
			"log_type": log_type,
			"checkin_id": doc.name,
			"time": str(doc.time),
			"slot_id": slot_id,
		}
	)
	return out
