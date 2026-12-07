import json
import frappe
from frappe.model.document import Document


class BiometricDeviceRequest(Document):
    def before_insert(self):
        doc = self
        # ============================================================
        # DIGITALSWEEP - BIOMETRIC DEVICE REQUEST PROCESSING
        # Version: 4.1 - Deletion Compatibility Fix
        # DocType: Biometric Device Request
        # Event: Before Insert
        # ============================================================

        BACKEND_VERSION = "4.1"
        REQUIRED_FIRMWARE = "4.1.0"

        ENABLE_LIVE_COMMANDS = False
        ENABLE_REGISTRATION = True
        ENABLE_DELETION = True
        ENABLE_DELETE_ALL = False
        ENABLE_ATTENDANCE = False

        MAX_ATTEMPTS = 3
        DUPLICATE_SECONDS = 60

        device_id = doc.device
        request_type = doc.request_type
        current_user = frappe.session.user
        now = frappe.utils.now_datetime()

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

        active_statuses = [
            "PROCESSING",
            "SCANNING_FIRST",
            "REMOVE_FINGER",
            "SCANNING_SECOND",
            "STORING",
            "DELETING",
            "SYNC_REQUIRED"
        ]

        # ============================================================
        # AUTHORIZATION
        # ============================================================

        if current_user == "Guest":
            frappe.throw("Authentication required")

        if not device_id:
            frappe.throw("Device ID required")

        if request_type not in ["POLL", "UPDATE", "ATTENDANCE"]:
            frappe.throw("Invalid request type")

        device = frappe.db.get_value(
            "Biometric Device",
            device_id,
            [
                "name",
                "api_user",
                "enabled",
                "busy",
                "active_command",
                "capacity",
                "used_slots",
                "free_slots",
                "last_heartbeat",
                "firmware_version"
            ],
            as_dict=True,
            for_update=True
        )

        if not device:
            frappe.throw("Unknown biometric device")

        if device.api_user != current_user:
            frappe.throw("Unauthorized device")

        if not device.enabled:
            frappe.throw("Device disabled")

        # ============================================================
        # DEVICE STATUS
        # ============================================================

        capacity = frappe.utils.cint(device.capacity)
        used = frappe.utils.cint(device.used_slots)
        free = frappe.utils.cint(device.free_slots)

        fresh = False

        if device.last_heartbeat:
            age = frappe.utils.time_diff_in_seconds(
                now,
                device.last_heartbeat
            )

            fresh = age >= 0 and age <= 90

        doc.accepted = 0
        doc.processed_on = now

        response = {
            "success": False,
            "device_id": device_id,
            "backend_version": BACKEND_VERSION
        }

        # ============================================================
        # LOAD FINGERPRINT MAPPINGS
        # ============================================================

        mappings = frappe.get_all(
            "Fingerprint Mapping",
            filters={
                "device": device_id
            },
            fields=[
                "name",
                "employee",
                "finger",
                "slot_id",
                "mapping_key",
                "slot_key"
            ],
            limit_page_length=0
        )

        occupied = []
        finger_keys = []
        snapshot = []
        mapping_error = ""

        if capacity <= 1 or capacity > 1024:
            mapping_error = "Invalid sensor capacity"

        if used < 0 or used >= capacity:
            mapping_error = "Invalid sensor count"

        if free != capacity - used:
            mapping_error = "Invalid free slot count"

        for m in mappings:

            slot = frappe.utils.cint(m.slot_id)

            if not m.employee:
                frappe.throw("Invalid mapping employee")

            if m.finger not in valid_fingers:
                frappe.throw("Invalid mapped finger")

            key = m.employee + "|" + m.finger

            if slot <= 0 or slot >= capacity:
                mapping_error = "Invalid mapped slot"

            if slot in occupied or key in finger_keys:
                mapping_error = "Duplicate mapping"

            if m.mapping_key != device_id + "|" + key:
                mapping_error = "Invalid mapping key"

            if m.slot_key != device_id + "|" + str(slot):
                mapping_error = "Invalid slot key"

            occupied.append(slot)
            finger_keys.append(key)

            snapshot.append({
                "name": m.name,
                "employee": m.employee,
                "finger": m.finger,
                "slot_id": slot,
                "mapping_key": m.mapping_key,
                "slot_key": m.slot_key
            })

        mapping_count = len(mappings)

        existing_active = frappe.db.exists(
            "Biometric Device Command",
            {
                "device": device_id,
                "status": ["in", active_statuses]
            }
        )

        sync_command = frappe.db.exists(
            "Biometric Device Command",
            {
                "device": device_id,
                "status": "SYNC_REQUIRED"
            }
        )

        # ============================================================
        # POLL
        # ============================================================

        if request_type == "POLL":

            doc.command_id = None
            doc.slot_id = 0
            doc.accepted = 1

            response.update({
                "success": True,
                "command_available": False,
                "preview": not ENABLE_LIVE_COMMANDS,
                "busy": False,
                "sync_required": False
            })

            if sync_command:

                response["busy"] = True
                response["sync_required"] = True

            elif device.busy or device.active_command or existing_active:

                response["busy"] = True

            else:

                pending = frappe.get_all(
                    "Biometric Device Command",
                    filters={
                        "device": device_id,
                        "status": "PENDING"
                    },
                    fields=["name"],
                    order_by="creation asc",
                    limit_page_length=1
                )

                if pending:

                    command = frappe.get_doc(
                        "Biometric Device Command",
                        pending[0].name
                    )

                    action = command.action
                    slot_id = 0
                    targets = []
                    employee_count = 0
                    selected_mapping = None
                    error = mapping_error

                    employee = frappe.db.get_value(
                        "Employee",
                        command.employee,
                        [
                            "name",
                            "employee_name",
                            "status",
                            "attendance_device_id"
                        ],
                        as_dict=True
                    )

                    if not employee:
                        error = "Employee not found"

                    if not fresh:
                        error = "Device heartbeat expired"

                    if mapping_count != used:
                        error = "Sensor mapping count mismatch"

                    if ENABLE_LIVE_COMMANDS:

                        if device.firmware_version != REQUIRED_FIRMWARE:
                            error = "Firmware upgrade required"

                    for m in snapshot:

                        if m["employee"] == command.employee:

                            employee_count = employee_count + 1

                            if m["finger"] == command.finger:
                                selected_mapping = m

                            if action == "DELETE_ALL_EMPLOYEE":
                                targets.append(m)

                    if employee_count > 10:
                        error = "Invalid employee fingerprint count"

                    # ================================================
                    # REGISTRATION
                    # ================================================

                    if action == "REGISTER":

                        if not ENABLE_REGISTRATION:
                            error = "Registration disabled"

                        elif not employee or employee.status != "Active":
                            error = "Employee is inactive"

                        elif command.finger not in valid_fingers:
                            error = "Invalid finger"

                        elif selected_mapping:
                            error = "Finger already registered"

                        elif employee_count >= 10:
                            error = "Employee fingerprint limit reached"

                        elif used >= capacity - 1:
                            error = "Sensor full"

                        if not error:

                            for candidate in range(1, capacity):

                                if candidate not in occupied:
                                    slot_id = candidate
                                    break

                            if slot_id == 0:
                                error = "No available slot"

                    # ================================================
                    # INDIVIDUAL FINGERPRINT DELETION
                    # ================================================

                    elif action == "DELETE":

                        if not ENABLE_DELETION:
                            error = "Deletion disabled"

                        elif not selected_mapping:
                            error = "Fingerprint not registered"

                        else:

                            slot_id = selected_mapping["slot_id"]

                            targets.append(selected_mapping)

                            if slot_id != frappe.utils.cint(command.slot_id):
                                error = "Deletion slot changed"

                    # ================================================
                    # EMPLOYEE-WISE FINGERPRINT DELETION
                    # ================================================

                    elif action == "DELETE_ALL_EMPLOYEE":

                        if not ENABLE_DELETE_ALL:
                            error = "Employee deletion disabled"

                        elif not targets:
                            error = "No employee fingerprints"

                    else:

                        error = "Unsupported action"

                    doc.command_id = command.name

                    # ================================================
                    # COMMAND REJECTION
                    # ================================================

                    if error:

                        doc.accepted = 0

                        response["success"] = False
                        response["error"] = error
                        response["command_id"] = command.name

                    else:

                        target_slots = []

                        for target in targets:

                            target_slots.append(
                                target["slot_id"]
                            )

                        expected_after = mapping_count + 1

                        if action != "REGISTER":

                            expected_after = (
                                mapping_count - len(targets)
                            )

                        # ============================================
                        # CLAIM COMMAND
                        # ============================================

                        if ENABLE_LIVE_COMMANDS:

                            command.slot_id = slot_id
                            command.status = "PROCESSING"
                            command.started_on = now
                            command.last_updated_on = now
                            command.status_message = "Command reserved"
                            command.error_message = ""

                            command.target_slots_json = json.dumps({
                                "action": action,
                                "employee": command.employee,
                                "slot_id": slot_id,
                                "capacity": capacity,
                                "mappings": snapshot,
                                "targets": targets,
                                "expected_after": expected_after
                            })

                            command.save(
                                ignore_permissions=True
                            )

                            frappe.db.set_value(
                                "Biometric Device",
                                device_id,
                                {
                                    "active_command": command.name,
                                    "busy": 1
                                }
                            )

                        doc.slot_id = slot_id

                        response.update({
                            "success": True,
                            "command_available": ENABLE_LIVE_COMMANDS,
                            "preview": not ENABLE_LIVE_COMMANDS,
                            "command_id": command.name,
                            "action": action,
                            "employee_id": command.employee,
                            "employee_name": employee.employee_name,
                            "attendance_device_id":
                                employee.attendance_device_id,
                            "finger": command.finger,
                            "slot_id": slot_id,
                            "status": command.status,
                            "allocation_check": "PASSED",
                            "capacity": capacity,
                            "usable_capacity": capacity - 1,
                            "used_slots": used,
                            "free_slots": free,
                            "expected_used_slots": mapping_count,
                            "expected_used_slots_after": expected_after,
                            "mapping_count": mapping_count,
                            "occupied_slots": occupied,
                            "target_slots": target_slots,
                            "employee_fingerprint_count": employee_count,
                            "max_attempts": MAX_ATTEMPTS,
                            "required_firmware": REQUIRED_FIRMWARE
                        })

        # ============================================================
        # UPDATE
        # ============================================================

        elif request_type == "UPDATE":

            if not doc.command_id:
                frappe.throw("Command ID required")

            command = frappe.get_doc(
                "Biometric Device Command",
                doc.command_id
            )

            if command.device != device_id:
                frappe.throw("Command device mismatch")

            slot_id = frappe.utils.cint(command.slot_id)

            if frappe.utils.cint(doc.slot_id) != slot_id:
                frappe.throw("Command slot mismatch")

            action = command.action
            requested = doc.status
            previous = command.status
            message = str(doc.status_message or "")[:500]

            if action not in [
                "REGISTER",
                "DELETE",
                "DELETE_ALL_EMPLOYEE"
            ]:
                frappe.throw("Unsupported action")

            # ========================================================
            # ALREADY COMPLETED COMMAND
            # ========================================================

            if previous in ["COMPLETED", "FAILED"]:

                if requested != previous:
                    frappe.throw("Command already finished")

                doc.accepted = 1

                response.update({
                    "success": True,
                    "accepted": True,
                    "command_id": command.name,
                    "status": previous,
                    "status_message": command.status_message,
                    "slot_id": slot_id
                })

            else:

                # ====================================================
                # ACTIVE COMMAND VERIFICATION
                # ====================================================

                if device.active_command != command.name:
                    frappe.throw("Command is not active")

                if device.firmware_version != REQUIRED_FIRMWARE:
                    frappe.throw("Firmware version mismatch")

                if not command.target_slots_json:
                    frappe.throw("Command snapshot missing")

                saved = json.loads(
                    command.target_slots_json
                )

                if saved["action"] != action:
                    frappe.throw("Command action changed")

                if saved["employee"] != command.employee:
                    frappe.throw("Command employee changed")

                if saved["slot_id"] != slot_id:
                    frappe.throw("Command slot changed")

                original = saved["mappings"]
                targets = saved["targets"]
                expected_after = saved["expected_after"]

                unchanged = len(original) == len(snapshot)

                for old_mapping in original:

                    if old_mapping not in snapshot:
                        unchanged = False

                # ====================================================
                # ALLOWED STATUS TRANSITIONS
                # ====================================================

                transitions = {
                    "PROCESSING": [
                        "SCANNING_FIRST",
                        "DELETING",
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
                        "SCANNING_FIRST",
                        "STORING",
                        "FAILED",
                        "SYNC_REQUIRED"
                    ],
                    "STORING": [
                        "COMPLETED",
                        "FAILED",
                        "SYNC_REQUIRED"
                    ],
                    "DELETING": [
                        "COMPLETED",
                        "FAILED",
                        "SYNC_REQUIRED"
                    ],
                    "SYNC_REQUIRED": [
                        "SYNC_REQUIRED"
                    ]
                }

                if previous not in active_statuses:
                    frappe.throw("Invalid active status")

                if requested != previous:

                    if requested not in transitions.get(previous, []):
                        frappe.throw("Invalid status transition")

                # ====================================================
                # REGISTRATION VALIDATION
                # ====================================================

                if action == "REGISTER":

                    if requested == "DELETING":
                        frappe.throw("Invalid registration transition")

                    if slot_id <= 0 or slot_id >= capacity:
                        frappe.throw("Invalid registration slot")

                    if command.finger not in valid_fingers:
                        frappe.throw("Invalid registration finger")

                # ====================================================
                # DELETION VALIDATION
                # ====================================================

                else:

                    if requested not in [
                        "DELETING",
                        "COMPLETED",
                        "FAILED",
                        "SYNC_REQUIRED"
                    ]:
                        frappe.throw("Invalid deletion transition")

                    if not targets or len(targets) > 10:
                        frappe.throw("Invalid deletion targets")

                    if action == "DELETE":

                        if len(targets) != 1:
                            frappe.throw("Invalid individual deletion")

                        if targets[0]["slot_id"] != slot_id:
                            frappe.throw("Invalid target slot")

                        if targets[0]["finger"] != command.finger:
                            frappe.throw("Invalid target finger")

                    if action == "DELETE_ALL_EMPLOYEE" and slot_id != 0:
                        frappe.throw("Invalid bulk deletion metadata")

                    checked_slots = []

                    for target in targets:

                        target_slot = target["slot_id"]

                        if target["employee"] != command.employee:
                            frappe.throw("Target employee mismatch")

                        if target not in original:
                            frappe.throw("Unauthorized deletion target")

                        if target_slot <= 0 or target_slot >= capacity:
                            frappe.throw("Invalid target slot")

                        if target_slot in checked_slots:
                            frappe.throw("Duplicate deletion target")

                        checked_slots.append(target_slot)

                # ====================================================
                # SYNCHRONIZATION CHECK
                # ====================================================

                final_status = requested
                final_message = message

                if mapping_error or not unchanged:

                    final_status = "SYNC_REQUIRED"
                    final_message = "Mapping verification failed"

                if saved["capacity"] != capacity:

                    final_status = "SYNC_REQUIRED"
                    final_message = "Sensor capacity changed"

                # ====================================================
                # REGISTRATION RETRY
                # ====================================================

                if previous == "SCANNING_SECOND":

                    if requested == "SCANNING_FIRST":

                        if message not in [
                            "Fingerprint mismatch - Attempt 2 of 3",
                            "Fingerprint mismatch - Attempt 3 of 3"
                        ]:
                            frappe.throw("Invalid registration retry")

                        if used != mapping_count:

                            final_status = "SYNC_REQUIRED"
                            final_message = "Sensor changed during retry"

                # ====================================================
                # PRE-WRITE VERIFICATION
                # ====================================================

                if requested in ["STORING", "DELETING"]:

                    if previous != requested:

                        if not fresh or used != mapping_count:

                            final_status = "SYNC_REQUIRED"
                            final_message = "Pre-write verification failed"

                        if action == "REGISTER":

                            employee_status = frappe.db.get_value(
                                "Employee",
                                command.employee,
                                "status"
                            )

                            if employee_status != "Active":

                                if final_status != "SYNC_REQUIRED":

                                    final_status = "FAILED"
                                    final_message = "Employee inactive"

                            if slot_id in occupied:

                                final_status = "SYNC_REQUIRED"
                                final_message = "Target slot occupied"

                # ====================================================
                # FAILED COMMAND
                # ====================================================

                if requested == "FAILED":

                    if previous in ["STORING", "DELETING"]:

                        final_status = "SYNC_REQUIRED"
                        final_message = "Sensor write requires verification"

                    elif used != mapping_count:

                        final_status = "SYNC_REQUIRED"
                        final_message = "Sensor count changed"

                # ====================================================
                # COMPLETED COMMAND
                # ====================================================

                if requested == "COMPLETED":

                    if not fresh or used != expected_after:

                        final_status = "SYNC_REQUIRED"
                        final_message = "Final sensor count mismatch"

                    if final_status == "COMPLETED":

                        # ============================================
                        # COMPLETE REGISTRATION
                        # ============================================

                        if action == "REGISTER":

                            if previous != "STORING":
                                frappe.throw("Storage not authorized")

                            if expected_after != mapping_count + 1:
                                frappe.throw("Invalid expected count")

                            mapping_key = (
                                device_id + "|" +
                                command.employee + "|" +
                                command.finger
                            )

                            slot_key = (
                                device_id + "|" +
                                str(slot_id)
                            )

                            if slot_id in occupied:
                                frappe.throw("Slot already mapped")

                            if frappe.db.exists(
                                "Fingerprint Mapping",
                                {
                                    "mapping_key": mapping_key
                                }
                            ):
                                frappe.throw("Finger already mapped")

                            mapping = frappe.get_doc({
                                "doctype": "Fingerprint Mapping",
                                "employee": command.employee,
                                "employee_name": command.employee_name,
                                "device": device_id,
                                "finger": command.finger,
                                "slot_id": slot_id,
                                "mapping_key": mapping_key,
                                "slot_key": slot_key,
                                "registered_on": now,
                                "registered_by": command.requested_by
                            })

                            mapping.insert(
                                ignore_permissions=True
                            )

                            final_message = (
                                "Fingerprint registered successfully"
                            )

                        # ============================================
                        # COMPLETE FINGERPRINT DELETION
                        # FRAPPE SAFE EXEC COMPATIBILITY FIX
                        # ============================================

                        else:

                            if previous != "DELETING":
                                frappe.throw("Deletion not authorized")

                            if expected_after != mapping_count - len(targets):
                                frappe.throw("Invalid deletion count")

                            # Verify all targets before deleting.

                            for target in targets:

                                if target not in snapshot:
                                    frappe.throw("Deletion mapping changed")

                                verified_mapping = frappe.db.exists(
                                    "Fingerprint Mapping",
                                    {
                                        "name": target["name"],
                                        "device": device_id,
                                        "employee": command.employee,
                                        "finger": target["finger"],
                                        "slot_id": target["slot_id"],
                                        "mapping_key": target["mapping_key"],
                                        "slot_key": target["slot_key"]
                                    }
                                )

                                if not verified_mapping:

                                    frappe.throw(
                                        "Deletion mapping verification failed"
                                    )

                            # Delete only the verified mapping documents.
                            # frappe.delete_doc is supported by this server.

                            for target in targets:

                                frappe.delete_doc(
                                    "Fingerprint Mapping",
                                    target["name"],
                                    ignore_permissions=True
                                )

                                # Verify the mapping no longer exists.

                                if frappe.db.exists(
                                    "Fingerprint Mapping",
                                    target["name"]
                                ):

                                    frappe.throw(
                                        "Fingerprint mapping deletion failed"
                                    )

                            # Verify the remaining mapping count.

                            remaining = frappe.db.count(
                                "Fingerprint Mapping",
                                {
                                    "device": device_id
                                }
                            )

                            if remaining != expected_after:

                                frappe.throw(
                                    "Deletion count verification failed"
                                )

                            final_message = (
                                str(len(targets)) +
                                " fingerprint(s) deleted successfully"
                            )

                # ====================================================
                # SAVE COMMAND STATUS
                # ====================================================

                command.status = final_status
                command.status_message = final_message
                command.last_updated_on = now

                if final_status in ["FAILED", "SYNC_REQUIRED"]:

                    command.error_message = final_message

                else:

                    command.error_message = ""

                if final_status in ["COMPLETED", "FAILED"]:

                    command.completed_on = now

                command.save(
                    ignore_permissions=True
                )

                # ====================================================
                # RELEASE DEVICE
                # ====================================================

                if final_status in ["COMPLETED", "FAILED"]:

                    frappe.db.set_value(
                        "Biometric Device",
                        device_id,
                        {
                            "active_command": None,
                            "busy": 0
                        }
                    )

                elif final_status == "SYNC_REQUIRED":

                    frappe.db.set_value(
                        "Biometric Device",
                        device_id,
                        {
                            "active_command": command.name,
                            "busy": 1
                        }
                    )

                doc.accepted = (
                    1 if final_status == requested else 0
                )

                response.update({
                    "success": True,
                    "accepted": final_status == requested,
                    "command_id": command.name,
                    "status": final_status,
                    "status_message": final_message,
                    "slot_id": slot_id
                })

        # ============================================================
        # AUTOMATIC IN / OUT ATTENDANCE
        # ============================================================

        elif request_type == "ATTENDANCE":

            slot_id = frappe.utils.cint(doc.slot_id)

            error = mapping_error
            matched = None

            # ========================================================
            # ATTENDANCE VALIDATION
            # ========================================================

            if not ENABLE_ATTENDANCE:

                error = "Attendance disabled"

            elif device.firmware_version != REQUIRED_FIRMWARE:

                error = "Firmware upgrade required"

            elif not fresh:

                error = "Device heartbeat expired"

            elif device.busy or device.active_command or existing_active:

                error = "Device busy"

            elif mapping_count != used:

                error = "Sensor mapping count mismatch"

            elif slot_id <= 0 or slot_id >= capacity:

                error = "Invalid fingerprint slot"

            # ========================================================
            # FIND MATCHED EMPLOYEE
            # ========================================================

            if not error:

                for m in snapshot:

                    if m["slot_id"] == slot_id:

                        matched = m

                if not matched:

                    error = "Fingerprint not registered"

            if not error:

                employee = frappe.db.get_value(
                    "Employee",
                    matched["employee"],
                    [
                        "name",
                        "employee_name",
                        "status"
                    ],
                    as_dict=True,
                    for_update=True
                )

                if not employee or employee.status != "Active":

                    error = "Employee inactive"

            # ========================================================
            # DETERMINE IN / OUT
            # ========================================================

            if not error:

                latest = frappe.get_all(
                    "Employee Checkin",
                    filters={
                        "employee": employee.name
                    },
                    fields=[
                        "name",
                        "time",
                        "log_type"
                    ],
                    order_by="time desc, creation desc",
                    limit_page_length=1
                )

                log_type = "IN"
                duplicate = False

                if latest:

                    elapsed = frappe.utils.time_diff_in_seconds(
                        now,
                        latest[0].time
                    )

                    if elapsed < 0:

                        error = (
                            "Existing checkin has future timestamp"
                        )

                    elif elapsed < DUPLICATE_SECONDS:

                        duplicate = True

                    if latest[0].log_type == "IN":

                        log_type = "OUT"

                    elif latest[0].log_type == "OUT":

                        log_type = "IN"

                    else:

                        error = (
                            "Previous checkin has no valid IN/OUT type"
                        )

                # ====================================================
                # DUPLICATE ATTENDANCE PROTECTION
                # ====================================================

                if not error:

                    if duplicate:

                        response.update({
                            "success": True,
                            "accepted": False,
                            "duplicate": True,
                            "employee_id": employee.name,
                            "employee_name": employee.employee_name,
                            "log_type": latest[0].log_type,
                            "status_message": "Attendance already recorded",
                            "slot_id": slot_id
                        })

                    # ================================================
                    # CREATE EMPLOYEE CHECKIN
                    # ================================================

                    else:

                        checkin = frappe.get_doc({
                            "doctype": "Employee Checkin",
                            "employee": employee.name,
                            "time": now,
                            "log_type": log_type,
                            "device_id": device_id
                        })

                        checkin.insert(
                            ignore_permissions=True
                        )

                        doc.accepted = 1

                        response.update({
                            "success": True,
                            "accepted": True,
                            "duplicate": False,
                            "employee_id": employee.name,
                            "employee_name": employee.employee_name,
                            "log_type": log_type,
                            "checkin_id": checkin.name,
                            "time": str(now),
                            "slot_id": slot_id,
                            "status_message": "Attendance recorded"
                        })

            # ========================================================
            # ATTENDANCE ERROR RESPONSE
            # ========================================================

            if error:

                response["error"] = error
                response["accepted"] = False

        # ============================================================
        # FINAL RESPONSE
        # ============================================================

        doc.response_json = json.dumps(response)

        doc.processed_on = frappe.utils.now_datetime()

        # ============================================================
        # END OF DIGITALSWEEP BIOMETRIC REQUEST PROCESSING
        # VERSION 4.1 - DELETION COMPATIBILITY FIX
        # ============================================================
