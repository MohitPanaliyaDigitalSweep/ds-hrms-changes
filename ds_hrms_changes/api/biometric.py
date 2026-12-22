# Copyright (c) 2026, Digital Sweep
# License: MIT. See license.txt
"""Ported from the working server-side scripts on the ESP32 backend."""

import frappe


def has_biometric_access(user):
    if user == "Administrator":
        return True

    for role in ("System Manager", "HR Manager", "HR User"):
        if frappe.db.exists(
            "Has Role",
            {
                "parent": user,
                "parenttype": "User",
                "role": role,
            },
        ):
            return True

    return False


ACTIVE_COMMAND_STATUSES = [
    "PROCESSING",
    "SCANNING_FIRST",
    "REMOVE_FINGER",
    "SCANNING_SECOND",
    "STORING",
    "DELETING",
    "SYNC_REQUIRED",
]


def reap_stale_commands(device_id):
    """Fail commands idle >30s and release the device."""

    now = frappe.utils.now_datetime()
    stale_before = frappe.utils.add_to_date(now, seconds=-30)

    stale = frappe.get_all(
        "Biometric Device Command",
        filters={
            "device": device_id,
            "status": ["in", ACTIVE_COMMAND_STATUSES],
            "last_updated_on": ["<", stale_before],
        },
        fields=["name"],
        limit_page_length=0,
    )

    for row in stale:
        frappe.db.set_value(
            "Biometric Device Command",
            row.name,
            {
                "status": "FAILED",
                "error_message": "Command timed out after 30 seconds",
                "completed_on": now,
                "last_updated_on": now,
            },
        )

    remaining = frappe.db.exists(
        "Biometric Device Command",
        {
            "device": device_id,
            "status": ["in", ACTIVE_COMMAND_STATUSES],
        },
    )

    device = frappe.db.get_value(
        "Biometric Device",
        device_id,
        ["busy", "active_command"],
        as_dict=True,
    )

    if device and not remaining and (device.busy or device.active_command):
        frappe.db.set_value(
            "Biometric Device",
            device_id,
            {"active_command": None, "busy": 0},
        )


@frappe.whitelist()
def biometric_delete_test():
    current_user = frappe.session.user

    if current_user != "Administrator":

        authorized = frappe.db.exists(
            "Has Role",
            {
                "parent": current_user,
                "parenttype": "User",
                "role": "System Manager"
            }
        )

        if not authorized:
            frappe.throw("Unauthorized")

    result = {}

    test_doc = frappe.get_doc({
        "doctype": "ToDo",
        "description": "DIGITALSWEEP Temporary Deletion Test",
        "status": "Open"
    })

    test_doc.insert(ignore_permissions=True)

    test_name = test_doc.name

    result["test_record_created"] = bool(
        frappe.db.exists("ToDo", test_name)
    )

    frappe.delete_doc(
        "ToDo",
        test_name,
        ignore_permissions=True
    )

    result["test_record_deleted"] = not bool(
        frappe.db.exists("ToDo", test_name)
    )

    result["success"] = (
        result["test_record_created"]
        and result["test_record_deleted"]
    )

    frappe.response["message"] = result
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_method_test():
    current_user = frappe.session.user

    frappe.response["message"] = {
        "success": True,
        "current_user": current_user,
        "request_method": str(frappe.request.method)
    }
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_get_device_status():

    # =============================================
    # DIGITALSWEEP - GET DEVICE STATUS API
    # =============================================

    current_user = frappe.session.user

    # =============================================
    # AUTHENTICATION
    # =============================================

    if current_user == "Guest":
        frappe.throw("Authentication required")

    # =============================================
    # REQUEST PARAMETERS
    # =============================================

    device_id = frappe.form_dict.get("device_id")

    if not device_id:
        frappe.throw("Device ID is required")

    # =============================================
    # FETCH DEVICE
    # =============================================

    if not frappe.db.exists(
        "Biometric Device",
        device_id
    ):
        frappe.throw("Biometric device not found")

    reap_stale_commands(device_id)

    device = frappe.get_doc(
        "Biometric Device",
        device_id
    )

    # =============================================
    # AUTHORIZATION
    # =============================================

    if not has_biometric_access(current_user) and device.api_user != current_user:
        frappe.throw("Unauthorized biometric access")

    # =============================================
    # DEVICE CONNECTIVITY
    # =============================================

    online = False
    heartbeat_age = None
    device_status = "OFFLINE"

    if device.last_heartbeat:

        heartbeat_age = frappe.utils.time_diff_in_seconds(
            frappe.utils.now_datetime(),
            device.last_heartbeat
        )

        if heartbeat_age >= 0 and heartbeat_age <= 90:
            online = True

    if not device.enabled:

        device_status = "DISABLED"
        online = False

    elif online:

        if device.busy or device.active_command:
            device_status = "BUSY"

        else:
            device_status = "ONLINE"

    # =============================================
    # SENSOR STORAGE
    # =============================================

    capacity = frappe.utils.cint(device.capacity)

    used_slots = frappe.utils.cint(device.used_slots)

    free_slots = frappe.utils.cint(device.free_slots)

    usable_capacity = max(0, capacity - 1)

    usage_percentage = 0

    if capacity > 0:

        usage_percentage = round(
            (used_slots * 100.0) / capacity,
            2
        )

    # =============================================
    # FINGERPRINT MAPPING STATISTICS
    # =============================================

    mappings = frappe.get_all(
        "Fingerprint Mapping",
        filters={
            "device": device_id
        },
        fields=[
            "employee",
            "slot_id"
        ],
        limit_page_length=0
    )

    registered_employees = []

    for mapping in mappings:

        if mapping.employee not in registered_employees:

            registered_employees.append(
                mapping.employee
            )

    total_registered_employees = len(
        registered_employees
    )

    total_fingerprints = len(mappings)

    # =============================================
    # DATABASE COUNT COMPARISON
    # =============================================

    count_matches = (
        total_fingerprints == used_slots
    )

    # =============================================
    # ACTIVE COMMAND INFORMATION
    # =============================================

    active_command = None

    if device.active_command:

        if frappe.db.exists(
            "Biometric Device Command",
            device.active_command
        ):

            command = frappe.get_doc(
                "Biometric Device Command",
                device.active_command
            )

            if command.device == device_id:

                active_command = {
                    "command_id": command.name,
                    "action": command.action,
                    "status": command.status,
                    "employee_id": command.employee,
                    "employee_name": command.employee_name,
                    "finger": command.finger,
                    "slot_id": command.slot_id,
                    "status_message": command.status_message
                }

                if command.status == "SYNC_REQUIRED":

                    device_status = "SYNC_REQUIRED"

    # =============================================
    # WIFI SIGNAL QUALITY
    # =============================================

    wifi_rssi = frappe.utils.cint(device.wifi_rssi)

    wifi_quality = "Unknown"

    if online and wifi_rssi < 0:

        if wifi_rssi >= -50:

            wifi_quality = "Excellent"

        elif wifi_rssi >= -60:

            wifi_quality = "Very Good"

        elif wifi_rssi >= -70:

            wifi_quality = "Good"

        elif wifi_rssi >= -80:

            wifi_quality = "Weak"

        else:

            wifi_quality = "Poor"

    # =============================================
    # RETURN RESPONSE
    # =============================================

    frappe.response["message"] = {

        "success": True,

        "device_id": device.device_id,

        "device_name": device.device_name,

        "enabled": bool(device.enabled),

        "online": online,

        "status": device_status,

        "busy": bool(
            device.busy or device.active_command
        ),

        "ip_address": device.ip_address,

        "sensor": device.sensor,

        "capacity": capacity,

        "usable_capacity": usable_capacity,

        "used_slots": used_slots,

        "free_slots": free_slots,

        "usage_percentage": usage_percentage,

        "wifi_rssi": wifi_rssi,

        "wifi_quality": wifi_quality,

        "last_heartbeat": (
            str(device.last_heartbeat)
            if device.last_heartbeat
            else None
        ),

        "heartbeat_age_seconds": heartbeat_age,

        "firmware_version": device.firmware_version,

        "total_registered_employees":
            total_registered_employees,

        "total_fingerprints":
            total_fingerprints,

        "count_matches": count_matches,

        "active_command": active_command

    }
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_get_fingerprints():

    # =============================================
    # DIGITALSWEEP - GET EMPLOYEE FINGERPRINTS API
    # =============================================

    current_user = frappe.session.user

    # =============================================
    # AUTHENTICATION
    # =============================================

    if current_user == "Guest":
        frappe.throw("Authentication required")

    # =============================================
    # AUTHORIZATION
    # =============================================

    if not has_biometric_access(current_user):
        frappe.throw("Unauthorized biometric access")

    # =============================================
    # REQUEST PARAMETERS
    # =============================================

    device_id = frappe.form_dict.get("device_id")
    employee_id = frappe.form_dict.get("employee_id")

    if not device_id:
        frappe.throw("Device ID is required")

    if not employee_id:
        frappe.throw("Employee ID is required")

    # =============================================
    # VALIDATE DEVICE
    # =============================================

    if not frappe.db.exists(
        "Biometric Device",
        device_id
    ):
        frappe.throw("Biometric device not found")

    # =============================================
    # VALIDATE EMPLOYEE
    # =============================================

    if not frappe.db.exists(
        "Employee",
        employee_id
    ):
        frappe.throw("Employee not found")

    employee = frappe.get_doc(
        "Employee",
        employee_id
    )

    # =============================================
    # FETCH REGISTERED FINGERPRINTS
    # =============================================

    fingerprints = frappe.get_all(
        "Fingerprint Mapping",
        filters={
            "device": device_id,
            "employee": employee_id
        },
        fields=[
            "name",
            "finger",
            "slot_id",
            "registered_on",
            "registered_by"
        ],
        order_by="slot_id asc",
        limit_page_length=0
    )

    # =============================================
    # CALCULATE REGISTERED FINGERS
    # =============================================

    valid_fingers = [
        "Left Thumb",
        "Left Index",
        "Left Middle",
        "Left Ring",
        "Left Little",
        "Right Thumb",
        "Right Index",
        "Right Middle",
        "Right Ring",
        "Right Little"
    ]

    registered_fingers = []

    for fingerprint in fingerprints:

        registered_fingers.append(
            fingerprint.finger
        )

    available_fingers = []

    for finger_name in valid_fingers:

        if finger_name not in registered_fingers:

            available_fingers.append(
                finger_name
            )

    # =============================================
    # RETURN RESPONSE
    # =============================================

    frappe.response["message"] = {
        "success": True,
        "device_id": device_id,
        "employee_id": employee_id,
        "employee_name": employee.employee_name,
        "total_registered": len(fingerprints),
        "total_available": len(available_fingers),
        "registered_fingers": registered_fingers,
        "available_fingers": available_fingers,
        "fingerprints": fingerprints
    }
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_update_command():

    # =============================================
    # DIGITALSWEEP - BIOMETRIC UPDATE COMMAND API
    # =============================================

    current_user = frappe.session.user

    if current_user == "Guest":
        frappe.throw("Authentication required")


    # =============================================
    # REQUEST PARAMETERS
    # =============================================

    device_id = frappe.form_dict.get("device_id")
    command_id = frappe.form_dict.get("command_id")
    new_status = frappe.form_dict.get("status")

    status_message = str(
        frappe.form_dict.get("status_message") or ""
    )[:500]

    reported_slot = frappe.utils.cint(
        frappe.form_dict.get("slot_id", 0)
    )

    if not device_id or not command_id:
        frappe.throw("Device ID and Command ID required")

    # =============================================
    # DEVICE AUTHENTICATION
    # =============================================

    if not frappe.db.exists("Biometric Device", device_id):
        frappe.throw("Unknown biometric device")

    reap_stale_commands(device_id)

    device = frappe.get_doc(
        "Biometric Device",
        device_id
    )

    if device.api_user != current_user:
        frappe.throw("Unauthorized device access")

    if not device.enabled:
        frappe.throw("Biometric device is disabled")

    # =============================================
    # COMMAND VALIDATION
    # =============================================

    if not frappe.db.exists(
        "Biometric Device Command",
        command_id
    ):
        frappe.throw("Command not found")

    command = frappe.get_doc(
        "Biometric Device Command",
        command_id
    )

    if command.device != device_id:
        frappe.throw("Command belongs to another device")

    valid_statuses = [
        "SCANNING_FIRST",
        "REMOVE_FINGER",
        "SCANNING_SECOND",
        "STORING",
        "DELETING",
        "COMPLETED",
        "FAILED",
        "SYNC_REQUIRED"
    ]

    if new_status not in valid_statuses:
        frappe.throw("Invalid command status")

    # =============================================
    # HANDLE REPEATED COMPLETION REPORTS
    # =============================================

    if command.status == "COMPLETED":

        if new_status != "COMPLETED":
            frappe.throw("Command already completed")

        if reported_slot != command.slot_id:
            frappe.throw("Slot ID mismatch")

        frappe.response["message"] = {
            "accepted": True,
            "command_id": command_id,
            "status": "COMPLETED"
        }

    else:

        # =========================================
        # VERIFY ACTIVE COMMAND
        # =========================================

        if device.active_command != command_id:
            frappe.throw("Command is not active")

        if command.status in [
            "FAILED",
            "CANCELLED",
            "SYNC_REQUIRED"
        ]:
            frappe.throw("Command requires review")

        if command.action not in ["REGISTER", "DELETE"]:
            frappe.throw("Unsupported command action")

        # =========================================
        # VALIDATE SLOT
        # =========================================

        if command.slot_id <= 0:
            frappe.throw("Invalid allocated slot")

        if command.slot_id >= device.capacity:
            frappe.throw("Slot outside sensor range")

        if reported_slot and reported_slot != command.slot_id:
            frappe.throw("Reported slot does not match command")

        # =========================================
        # VALIDATE STATUS TRANSITION
        # =========================================

        transitions = {}

        if command.action == "REGISTER":

            transitions = {
                "PROCESSING": [
                    "SCANNING_FIRST",
                    "FAILED",
                    "SYNC_REQUIRED"
                ],
                "SCANNING_FIRST": [
                    "REMOVE_FINGER",
                    "FAILED",
                    "SYNC_REQUIRED"
                ],
                "REMOVE_FINGER": [
                    "SCANNING_SECOND",
                    "FAILED",
                    "SYNC_REQUIRED"
                ],
                "SCANNING_SECOND": [
                    "STORING",
                    "FAILED",
                    "SYNC_REQUIRED"
                ],
                "STORING": [
                    "COMPLETED",
                    "FAILED",
                    "SYNC_REQUIRED"
                ]
            }

        elif command.action == "DELETE":

            transitions = {
                "PROCESSING": [
                    "DELETING",
                    "FAILED",
                    "SYNC_REQUIRED"
                ],
                "DELETING": [
                    "COMPLETED",
                    "FAILED",
                    "SYNC_REQUIRED"
                ]
            }

        allowed = transitions.get(command.status, [])

        if new_status != command.status:
            if new_status not in allowed:
                frappe.throw("Invalid command status transition")

        if new_status == "COMPLETED":
            if reported_slot != command.slot_id:
                frappe.throw("Completion requires matching slot ID")

        # =========================================
        # PREPARE MAPPING KEYS
        # =========================================

        mapping_key = (
            device_id + "|" +
            command.employee + "|" +
            command.finger
        )

        slot_key = (
            device_id + "|" +
            str(command.slot_id)
        )

        final_status = new_status
        final_message = status_message

        # =========================================
        # SUCCESSFUL REGISTRATION
        # =========================================

        if new_status == "COMPLETED":

            if command.action == "REGISTER":

                existing_mapping = frappe.db.exists(
                    "Fingerprint Mapping",
                    {
                        "mapping_key": mapping_key
                    }
                )

                existing_slot = frappe.db.exists(
                    "Fingerprint Mapping",
                    {
                        "slot_key": slot_key
                    }
                )

                if existing_mapping or existing_slot:

                    final_status = "SYNC_REQUIRED"
                    final_message = (
                        "Fingerprint mapping conflict. "
                        "Manual verification required."
                    )

                else:

                    mapping = frappe.get_doc({
                        "doctype": "Fingerprint Mapping",
                        "employee": command.employee,
                        "employee_name": command.employee_name,
                        "device": device_id,
                        "finger": command.finger,
                        "slot_id": command.slot_id,
                        "mapping_key": mapping_key,
                        "slot_key": slot_key,
                        "registered_on": frappe.utils.now_datetime(),
                        "registered_by": command.requested_by
                    })

                    mapping.insert(ignore_permissions=True)

            # =====================================
            # SUCCESSFUL DELETION
            # =====================================

            elif command.action == "DELETE":

                mapping_name = frappe.db.get_value(
                    "Fingerprint Mapping",
                    {
                        "device": device_id,
                        "employee": command.employee,
                        "finger": command.finger,
                        "slot_id": command.slot_id
                    },
                    "name"
                )

                if mapping_name:

                    frappe.delete_doc(
                        "Fingerprint Mapping",
                        mapping_name,
                        ignore_permissions=True
                    )

                else:

                    final_status = "SYNC_REQUIRED"
                    final_message = (
                        "Fingerprint mapping not found. "
                        "Manual verification required."
                    )

        # =========================================
        # HANDLE UNCERTAIN SENSOR OPERATIONS
        # =========================================

        if new_status == "FAILED":

            if command.status in ["STORING", "DELETING"]:

                final_status = "SYNC_REQUIRED"

                final_message = (
                    "Sensor operation requires verification. "
                    + status_message
                )

        # =========================================
        # UPDATE COMMAND RECORD
        # =========================================

        command.status = final_status
        command.status_message = final_message
        command.last_updated_on = frappe.utils.now_datetime()

        if final_status in ["FAILED", "SYNC_REQUIRED"]:
            command.error_message = final_message

        if final_status in ["COMPLETED", "FAILED"]:
            command.completed_on = frappe.utils.now_datetime()

        command.save(ignore_permissions=True)

        # =========================================
        # RELEASE DEVICE AFTER TERMINAL STATUS
        # =========================================

        if final_status in ["COMPLETED", "FAILED"]:

            frappe.db.set_value(
                "Biometric Device",
                device_id,
                {
                    "active_command": None,
                    "busy": 0
                }
            )

        # Keep active command reserved when
        # synchronization is required.

        # =========================================
        # RESPONSE TO ESP32
        # =========================================

        frappe.response["message"] = {
            "accepted": final_status == new_status,
            "command_id": command_id,
            "status": final_status,
            "status_message": final_message,
            "slot_id": command.slot_id
        }
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_create_command():

    # =============================================
    # DIGITALSWEEP - BIOMETRIC COMMAND VALIDATION
    # Document Event: Before Insert
    # =============================================

    current_user = frappe.session.user

    # =============================================
    # AUTHENTICATION AND AUTHORIZATION
    # =============================================

    if current_user == "Guest":
        frappe.throw("Authentication required")

    if current_user != "Administrator":

        authorized = frappe.db.exists(
            "Has Role",
            {
                "parent": current_user,
                "parenttype": "User",
                "role": "System Manager"
            }
        )

        if not authorized:
            frappe.throw("Unauthorized biometric operation")

    # =============================================
    # COMMAND PARAMETERS
    # =============================================

    device_id = doc.device
    employee_id = doc.employee
    action = doc.action
    finger_name = doc.finger

    valid_fingers = [
        "Left Thumb",
        "Left Index",
        "Left Middle",
        "Left Ring",
        "Left Little",
        "Right Thumb",
        "Right Index",
        "Right Middle",
        "Right Ring",
        "Right Little"
    ]

    # =============================================
    # BASIC VALIDATION
    # =============================================

    if not device_id:
        frappe.throw("Device ID is required")

    if not employee_id:
        frappe.throw("Employee ID is required")

    if action not in ["REGISTER", "DELETE"]:
        frappe.throw("Unsupported biometric action")

    if finger_name not in valid_fingers:
        frappe.throw("Invalid finger selection")

    if not frappe.db.exists(
        "Biometric Device",
        device_id
    ):
        frappe.throw("Biometric device not found")

    if not frappe.db.exists(
        "Employee",
        employee_id
    ):
        frappe.throw("Employee not found")

    device = frappe.get_doc(
        "Biometric Device",
        device_id
    )

    employee = frappe.get_doc(
        "Employee",
        employee_id
    )

    # =============================================
    # DEVICE VALIDATION
    # =============================================

    if not device.enabled:
        frappe.throw("Biometric device is disabled")

    if not device.last_heartbeat:
        frappe.throw("Device has not connected yet")

    heartbeat_age = frappe.utils.time_diff_in_seconds(
        frappe.utils.now_datetime(),
        device.last_heartbeat
    )

    if heartbeat_age < 0 or heartbeat_age > 90:
        frappe.throw("Biometric device is offline")

    if device.busy or device.active_command:
        frappe.throw("Biometric device is busy")

    # =============================================
    # EMPLOYEE VALIDATION
    # =============================================

    if action == "REGISTER":

        if employee.status != "Active":
            frappe.throw("Employee is not active")

    # =============================================
    # CHECK ACTIVE COMMANDS
    # =============================================

    active_statuses = [
        "PENDING",
        "PROCESSING",
        "SCANNING_FIRST",
        "REMOVE_FINGER",
        "SCANNING_SECOND",
        "STORING",
        "DELETING",
        "SYNC_REQUIRED"
    ]

    active_command = frappe.db.exists(
        "Biometric Device Command",
        {
            "device": device_id,
            "status": ["in", active_statuses]
        }
    )

    if active_command:
        frappe.throw(
            "Another biometric command is pending "
            "or requires attention"
        )

    # =============================================
    # SENSOR CAPACITY
    # =============================================

    capacity = frappe.utils.cint(
        device.capacity
    )

    used_slots = frappe.utils.cint(
        device.used_slots
    )

    if capacity <= 1:
        frappe.throw("Invalid sensor capacity")

    if used_slots < 0 or used_slots > capacity:
        frappe.throw("Invalid sensor slot count")

    # =============================================
    # CHECK DATABASE CONSISTENCY
    # =============================================

    mapping_count = frappe.db.count(
        "Fingerprint Mapping",
        {
            "device": device_id
        }
    )

    if mapping_count != used_slots:

        frappe.throw(
            "Fingerprint database count mismatch. "
            "Synchronization required."
        )

    # =============================================
    # CHECK EXISTING FINGERPRINT
    # =============================================

    existing_mapping = frappe.db.get_value(
        "Fingerprint Mapping",
        {
            "device": device_id,
            "employee": employee_id,
            "finger": finger_name
        },
        ["name", "slot_id"],
        as_dict=True
    )

    slot_id = 0

    # =============================================
    # REGISTRATION VALIDATION
    # =============================================

    if action == "REGISTER":

        if existing_mapping:

            frappe.throw(
                "Selected finger is already registered"
            )

        # Slot zero is reserved

        if used_slots >= capacity - 1:

            frappe.throw(
                "Fingerprint sensor is full"
            )

        # Slot will be assigned during polling

        slot_id = 0

    # =============================================
    # DELETION VALIDATION
    # =============================================

    elif action == "DELETE":

        if not existing_mapping:

            frappe.throw(
                "Selected finger is not registered"
            )

        slot_id = frappe.utils.cint(
            existing_mapping.slot_id
        )

        if slot_id <= 0 or slot_id >= capacity:

            frappe.throw(
                "Invalid fingerprint slot"
            )

    # =============================================
    # INITIALIZE COMMAND
    # =============================================

    now = frappe.utils.now_datetime()

    doc.status = "PENDING"

    doc.employee_name = employee.employee_name

    doc.attendance_device_id = (
        employee.attendance_device_id
    )

    doc.slot_id = slot_id

    doc.requested_by = current_user

    doc.requested_on = now

    doc.last_updated_on = now

    doc.started_on = None

    doc.completed_on = None

    doc.error_message = ""

    doc.status_message = (
        "Waiting for biometric device"
    )

    return frappe.response.get("message")


@frappe.whitelist()
def biometric_get_command():

    # =============================================
    # DIGITALSWEEP - COMMAND AVAILABILITY API
    # =============================================

    current_user = frappe.session.user

    if current_user == "Guest":
        frappe.throw("Authentication required")

    device_id = frappe.form_dict.get("device_id")

    if not device_id:
        frappe.throw("Device ID required")

    # =============================================
    # DEVICE AUTHENTICATION
    # =============================================

    if not frappe.db.exists(
        "Biometric Device",
        device_id
    ):
        frappe.throw("Unknown biometric device")

    reap_stale_commands(device_id)

    device = frappe.get_doc(
        "Biometric Device",
        device_id
    )

    if device.api_user != current_user:
        frappe.throw("Unauthorized device access")

    if not device.enabled:
        frappe.throw("Biometric device is disabled")

    # =============================================
    # DEFAULT RESPONSE
    # =============================================

    response = {
        "success": True,
        "device_id": device_id,
        "command_available": False,
        "busy": False,
        "sync_required": False
    }

    # =============================================
    # CHECK ACTIVE COMMAND
    # =============================================

    if device.active_command:

        response["busy"] = True

        active_status = frappe.db.get_value(
            "Biometric Device Command",
            device.active_command,
            "status"
        )

        if active_status == "SYNC_REQUIRED":
            response["sync_required"] = True

    elif device.busy:

        response["busy"] = True

    else:

        active_statuses = [
            "PROCESSING",
            "SCANNING_FIRST",
            "REMOVE_FINGER",
            "SCANNING_SECOND",
            "STORING",
            "DELETING",
            "SYNC_REQUIRED"
        ]

        existing_active = frappe.db.exists(
            "Biometric Device Command",
            {
                "device": device_id,
                "status": ["in", active_statuses]
            }
        )

        if existing_active:

            response["busy"] = True

            active_status = frappe.db.get_value(
                "Biometric Device Command",
                existing_active,
                "status"
            )

            if active_status == "SYNC_REQUIRED":
                response["sync_required"] = True

        else:

            pending_command = frappe.db.exists(
                "Biometric Device Command",
                {
                    "device": device_id,
                    "status": "PENDING"
                }
            )

            if pending_command:
                response["command_available"] = True

    # =============================================
    # RETURN RESPONSE
    # =============================================

    frappe.response["message"] = response
    return frappe.response.get("message")


@frappe.whitelist()
def biometric_heartbeat():

    # ==================================================
    # DIGITALSWEEP - BIOMETRIC HEARTBEAT
    # Version 2.2
    # ==================================================

    current_user = frappe.session.user

    device_id = frappe.form_dict.get("device_id")

    # ==================================================
    # AUTHENTICATION
    # ==================================================

    if current_user == "Guest":
        frappe.throw("Authentication required")

    if not device_id:
        frappe.throw("Device ID is required")

    if not frappe.db.exists(
        "Biometric Device",
        device_id
    ):
        frappe.throw("Unknown biometric device")

    reap_stale_commands(device_id)

    # ==================================================
    # LOCK DEVICE RECORD
    # ==================================================

    device = frappe.db.get_value(
        "Biometric Device",
        device_id,
        [
            "name",
            "api_user",
            "enabled",
            "active_command"
        ],
        as_dict=True,
        for_update=True
    )

    if not device:
        frappe.throw("Device not found")

    if device.api_user != current_user:
        frappe.throw("Unauthorized device access")

    if not device.enabled:
        frappe.throw("Biometric device is disabled")

    # ==================================================
    # READ SENSOR INFORMATION
    # ==================================================

    capacity = frappe.utils.cint(
        frappe.form_dict.get("capacity", 0)
    )

    used_slots = frappe.utils.cint(
        frappe.form_dict.get("used_slots", 0)
    )

    wifi_rssi = frappe.utils.cint(
        frappe.form_dict.get("wifi_rssi", 0)
    )

    reported_busy = frappe.utils.cint(
        frappe.form_dict.get("busy", 0)
    )

    firmware_version = str(
        frappe.form_dict.get("firmware_version") or ""
    )[:50]

    ip_address = str(
        frappe.form_dict.get("ip_address") or ""
    )[:100]

    sensor = str(
        frappe.form_dict.get("sensor") or "R307"
    )[:50]

    # ==================================================
    # VALIDATION
    # ==================================================

    if capacity <= 0:
        frappe.throw("Invalid sensor capacity")

    if used_slots < 0 or used_slots > capacity:
        frappe.throw("Invalid used slot count")

    if reported_busy not in [0, 1]:
        frappe.throw("Invalid busy status")

    # ==================================================
    # PRESERVE ACTIVE COMMAND RESERVATION
    # ==================================================

    active_statuses = [
        "PROCESSING",
        "SCANNING_FIRST",
        "REMOVE_FINGER",
        "SCANNING_SECOND",
        "STORING",
        "DELETING",
        "SYNC_REQUIRED"
    ]

    existing_active = frappe.db.exists(
        "Biometric Device Command",
        {
            "device": device_id,
            "status": ["in", active_statuses]
        }
    )

    busy = 0

    if device.active_command or existing_active:
        busy = 1

    free_slots = capacity - used_slots

    now = frappe.utils.now_datetime()

    # ==================================================
    # UPDATE HEARTBEAT FIELDS ONLY
    # ==================================================

    values = {
        "ip_address": ip_address,
        "sensor": sensor,
        "capacity": capacity,
        "used_slots": used_slots,
        "free_slots": free_slots,
        "wifi_rssi": wifi_rssi,
        "busy": busy,
        "last_heartbeat": now
    }

    if firmware_version:
        values["firmware_version"] = firmware_version

    frappe.db.set_value(
        "Biometric Device",
        device_id,
        values
    )

    # ==================================================
    # DETERMINE DEVICE STATUS
    # ==================================================

    device_status = "ONLINE"

    if busy:
        device_status = "BUSY"

    # ==================================================
    # RETURN RESPONSE
    # ==================================================

    frappe.response["message"] = {
        "success": True,
        "device_id": device_id,
        "status": device_status,
        "capacity": capacity,
        "used_slots": used_slots,
        "free_slots": free_slots,
        "busy": busy,
        "firmware_version": firmware_version,
        "active_command": device.active_command,
        "last_heartbeat": str(now)
    }

    # ==================================================
    # END
    # ==================================================
    return frappe.response.get("message")


def reconcile_device_mappings(device_id):
    """Rebuild mappings from the latest completed register/delete per slot."""

    if not frappe.db.exists("Biometric Device", device_id):
        return {"matched": False, "error": "Device not found"}

    device = frappe.db.get_value(
        "Biometric Device",
        device_id,
        ["used_slots", "capacity"],
        as_dict=True
    )

    used = frappe.utils.cint(device.used_slots)
    capacity = frappe.utils.cint(device.capacity)

    mappings = frappe.get_all(
        "Fingerprint Mapping",
        filters={"device": device_id},
        fields=[
            "name",
            "employee",
            "finger",
            "slot_id",
            "mapping_key",
            "slot_key"
        ],
        order_by="slot_id asc",
        limit_page_length=0
    )

    by_slot = {}

    for mapping in mappings:
        by_slot[frappe.utils.cint(mapping.slot_id)] = mapping

    commands = frappe.get_all(
        "Biometric Device Command",
        filters={
            "device": device_id,
            "status": "COMPLETED",
            "action": ["in", ["REGISTER", "DELETE"]],
            "slot_id": [">", 0]
        },
        fields=[
            "name",
            "action",
            "employee",
            "employee_name",
            "finger",
            "slot_id",
            "requested_by",
            "owner",
            "creation"
        ],
        order_by="creation asc",
        limit_page_length=0
    )

    latest = {}

    for command in commands:
        latest[frappe.utils.cint(command.slot_id)] = command

    changed = False

    for slot, command in latest.items():

        if slot <= 0 or slot >= capacity:
            continue

        mapping = by_slot.get(slot)

        if command.action == "REGISTER":

            mapping_key = (
                device_id + "|" +
                command.employee + "|" +
                (command.finger or "")
            )

            slot_key = device_id + "|" + str(slot)

            if not mapping:

                frappe.get_doc({
                    "doctype": "Fingerprint Mapping",
                    "employee": command.employee,
                    "employee_name": command.employee_name,
                    "device": device_id,
                    "finger": command.finger,
                    "slot_id": slot,
                    "mapping_key": mapping_key,
                    "slot_key": slot_key,
                    "registered_on": frappe.utils.now_datetime(),
                    "registered_by": (
                        command.requested_by or
                        command.owner or
                        "Administrator"
                    )
                }).insert(ignore_permissions=True)

                changed = True

            elif (
                mapping.employee != command.employee or
                mapping.finger != command.finger or
                mapping.mapping_key != mapping_key or
                mapping.slot_key != slot_key
            ):

                frappe.db.set_value(
                    "Fingerprint Mapping",
                    mapping.name,
                    {
                        "employee": command.employee,
                        "employee_name": command.employee_name,
                        "finger": command.finger,
                        "mapping_key": mapping_key,
                        "slot_key": slot_key
                    }
                )

                changed = True

        elif mapping:

            frappe.delete_doc(
                "Fingerprint Mapping",
                mapping.name,
                ignore_permissions=True
            )

            changed = True

    count = frappe.db.count(
        "Fingerprint Mapping",
        {"device": device_id}
    )

    matched = count == used

    if matched and changed:

        sync_commands = frappe.get_all(
            "Biometric Device Command",
            filters={
                "device": device_id,
                "status": "SYNC_REQUIRED"
            },
            pluck="name"
        )

        for name in sync_commands:

            frappe.db.set_value(
                "Biometric Device Command",
                name,
                {
                    "status": "FAILED",
                    "error_message": "Mapping auto-repaired from command history"
                }
            )

        frappe.db.set_value(
            "Biometric Device",
            device_id,
            {"busy": 0, "active_command": None}
        )

    return {
        "matched": matched,
        "repaired": changed,
        "mapping_count": count,
        "used_slots": used
    }

