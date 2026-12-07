# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Biometric device webhook.

Devices (or a middleware) push attendance logs over HTTP. Each log is turned
into a stock HRMS ``Employee Checkin``; stock Shift Type automation then marks
Attendance. Nothing in HRMS is patched.
"""

import hmac
import json

import frappe
from frappe import _
from frappe.utils import now_datetime

from hrms.hr.doctype.employee_checkin.employee_checkin import add_log_based_on_employee_field

DEVICE = "Biometric Device"
SYNC_LOG = "Biometric Sync Log"


def _get_token():
	try:
		header_token = frappe.get_request_header("X-Device-Token")
	except Exception:
		header_token = None
	return header_token or frappe.form_dict.get("token")


def _authenticate(device_code: str):
	device = frappe.db.get_value(
		DEVICE, {"device_code": device_code, "is_active": 1}, ["name", "secret_key"], as_dict=True
	)
	if not device:
		frappe.throw(_("Unknown or inactive biometric device"), frappe.PermissionError)
	token = _get_token()
	if not token or not device.secret_key or not hmac.compare_digest(str(token), str(device.secret_key)):
		frappe.throw(_("Invalid device token"), frappe.PermissionError)
	return device


def _employee_for_user(device_name: str, device_user_id: str) -> str | None:
	mapping = frappe.db.get_value(
		"Biometric Device Employee",
		{"parent": device_name, "device_user_id": str(device_user_id), "active": 1},
		"employee",
	)
	if mapping:
		return mapping
	return frappe.db.get_value("Employee", {"attendance_device_id": str(device_user_id)}) or None


def _log_type(employee: str, timestamp, requested: str | None) -> str:
	if requested in ("IN", "OUT"):
		return requested
	date = str(timestamp)[:10]
	count = frappe.db.count(
		"Employee Checkin",
		filters=[["employee", "=", employee], ["time", "between", [f"{date} 00:00:00", f"{date} 23:59:59"]]],
	)
	return "IN" if count % 2 == 0 else "OUT"


def _process(device, logs: list) -> dict:
	created = failed = 0
	messages = []
	for index, log in enumerate(logs):
		try:
			user_id = log.get("user_id") or log.get("employee_field_value") or log.get("device_user_id")
			timestamp = log.get("timestamp") or log.get("time")
			if not user_id or not timestamp:
				raise ValueError("user_id and timestamp are required")
			employee = _employee_for_user(device.name, str(user_id))
			if not employee:
				raise ValueError(f"No employee mapped to device user {user_id}")
			log_type = _log_type(employee, timestamp, log.get("log_type"))
			add_log_based_on_employee_field(
				employee_field_value=employee,
				timestamp=timestamp,
				device_id=log.get("device_id") or device.name,
				log_type=log_type,
				employee_fieldname="name",
			)
			created += 1
		except Exception as e:
			failed += 1
			messages.append(f"Row {index + 1}: {e}")
	return {"created": created, "failed": failed, "message": "\n".join(messages)}


def _write_log(device, device_code, logs, result):
	status = "Success" if not result["failed"] else ("Partial" if result["created"] else "Failed")
	frappe.get_doc(
		{
			"doctype": SYNC_LOG,
			"device": device.name,
			"device_code": device_code,
			"status": status,
			"synced_at": now_datetime(),
			"total_logs": len(logs),
			"created_logs": result["created"],
			"failed_logs": result["failed"],
			"message": result["message"],
			"payload": json.dumps(logs, default=str),
		}
	).insert(ignore_permissions=True)
	frappe.db.set_value(DEVICE, device.name, {"last_sync_at": now_datetime(), "last_sync_status": status})
	return status


@frappe.whitelist()
def heartbeat(**kwargs):
	"""POST /api/method/biometric_heartbeat (mapped via override_whitelisted_methods)."""
	from ds_hrms_changes.api.biometric_protocol import heartbeat as _heartbeat

	args = kwargs or frappe.form_dict
	return _heartbeat(
		args.get("device_id"),
		ip_address=args.get("ip_address"),
		sensor=args.get("sensor"),
		capacity=args.get("capacity"),
		used_slots=args.get("used_slots"),
		wifi_rssi=args.get("wifi_rssi"),
		firmware_version=args.get("firmware_version"),
		busy=args.get("busy", 0),
	)


@frappe.whitelist()
def get_command(device_id: str | None = None):
	"""GET /api/method/biometric_get_command?device_id=..."""
	from ds_hrms_changes.api.biometric_protocol import command_payload

	device_id = device_id or frappe.form_dict.get("device_id")
	return command_payload(device_id, claim=False)


@frappe.whitelist(allow_guest=True)
def receive_logs(device_code: str | None = None, logs: str | list | None = None):
	"""HTTP endpoint for devices. Auth via X-Device-Token header or token param."""
	device_code = device_code or frappe.form_dict.get("device_code")
	device = _authenticate(device_code)
	if isinstance(logs, str):
		try:
			logs = json.loads(logs)
		except Exception:
			frappe.throw(_("logs must be a JSON array"))
	if not isinstance(logs, list) or not logs:
		frappe.throw(_("No attendance logs received"))

	frappe.set_user("Administrator")
	result = _process(device, logs)
	status = _write_log(device, device_code, logs, result)
	return {"status": status, "created": result["created"], "failed": result["failed"], "message": result["message"]}


@frappe.whitelist()
def retry_sync(name: str):
	"""Replay a failed/partial sync log after fixing the mapping."""
	if not ({"HR Manager", "HR User", "System Manager"} & set(frappe.get_roles())):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	log = frappe.get_doc(SYNC_LOG, name)
	device = frappe.get_doc(DEVICE, log.device)
	logs = json.loads(log.payload or "[]")
	result = _process(device, logs)
	status = _write_log(device, log.device_code, logs, result)
	return {"status": status, "created": result["created"], "failed": result["failed"]}


@frappe.whitelist()
def test_device(device_code: str):
	"""Check that the device exists and return the webhook URL for testing."""
	if not ({"HR Manager", "HR User", "System Manager"} & set(frappe.get_roles())):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	device = frappe.db.get_value(DEVICE, {"device_code": device_code}, ["name", "is_active", "secret_key"], as_dict=True)
	if not device:
		frappe.throw(_("Device not found"))
	return {
		"device": device.name,
		"active": bool(device.is_active),
		"endpoint": "/api/method/ds_hrms_changes.api.biometric.receive_logs",
		"token_configured": bool(device.secret_key),
	}
