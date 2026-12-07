import json
import frappe
from frappe.model.document import Document


class BiometricDeviceCommand(Document):
    def before_insert(self):
        doc = self
        # ============================================================
        # DIGITALSWEEP - BIOMETRIC COMMAND VALIDATION
        # Version: 4.1
        # DocType: Biometric Device Command
        # Event: Before Insert
        # ============================================================

        VALIDATION_VERSION = "4.1"

        ENABLE_REGISTRATION = True
        ENABLE_DELETION = True
        ENABLE_DELETE_ALL = False

        REQUIRED_FIRMWARE = "4.1.0"

        current_user = frappe.session.user

        # ============================================================
        # AUTHORIZATION
        # ============================================================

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

        # ============================================================
        # COMMAND PARAMETERS
        # ============================================================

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

        # ============================================================
        # BASIC VALIDATION
        # ============================================================

        if not device_id:
            frappe.throw("Device ID is required")

        if not employee_id:
            frappe.throw("Employee ID is required")

        if action not in [
            "REGISTER",
            "DELETE",
            "DELETE_ALL_EMPLOYEE"
        ]:
            frappe.throw("Unsupported biometric action")

        # ============================================================
        # ACTION ENABLEMENT
        # ============================================================

        if action == "REGISTER":

            if not ENABLE_REGISTRATION:
                frappe.throw("Fingerprint registration is disabled")

        elif action == "DELETE":

            if not ENABLE_DELETION:
                frappe.throw("Fingerprint deletion is disabled")

        elif action == "DELETE_ALL_EMPLOYEE":

            if not ENABLE_DELETE_ALL:
                frappe.throw("Delete all fingerprints is disabled")

        # ============================================================
        # FINGER VALIDATION
        # ============================================================

        if action in ["REGISTER", "DELETE"]:

            if finger_name not in valid_fingers:
                frappe.throw("Invalid finger selection")

        else:

            finger_name = None

        # ============================================================
        # LOCK DEVICE
        # ============================================================

        device = frappe.db.get_value(
            "Biometric Device",
            device_id,
            [
                "name",
                "enabled",
                "busy",
                "active_command",
                "last_heartbeat",
                "capacity",
                "used_slots",
                "free_slots",
                "api_user",
                "firmware_version"
            ],
            as_dict=True,
            for_update=True
        )

        if not device:
            frappe.throw("Biometric device not found")

        # ============================================================
        # EMPLOYEE VALIDATION
        # ============================================================

        if not frappe.db.exists("Employee", employee_id):
            frappe.throw("Employee not found")

        employee = frappe.get_doc(
            "Employee",
            employee_id
        )

        if action == "REGISTER":

            if employee.status != "Active":
                frappe.throw("Employee is not active")

        # Deletion is permitted for inactive employees
        # once deletion functionality is enabled.

        # ============================================================
        # DEVICE VALIDATION
        # ============================================================

        if not device.enabled:
            frappe.throw("Biometric device is disabled")

        if not device.api_user:
            frappe.throw("Device API user is not configured")

        if not device.last_heartbeat:
            frappe.throw("Device has not connected yet")

        now = frappe.utils.now_datetime()

        heartbeat_age = frappe.utils.time_diff_in_seconds(
            now,
            device.last_heartbeat
        )

        if heartbeat_age < 0 or heartbeat_age > 90:
            frappe.throw("Biometric device is offline")

        if device.firmware_version != REQUIRED_FIRMWARE:

            frappe.throw(
                "Device firmware upgrade required. "
                "Expected firmware: " +
                REQUIRED_FIRMWARE
            )

        # ============================================================
        # SYNCHRONIZATION VALIDATION
        # ============================================================

        sync_command = frappe.db.exists(
            "Biometric Device Command",
            {
                "device": device_id,
                "status": "SYNC_REQUIRED"
            }
        )

        if sync_command:

            frappe.throw(
                "Device synchronization required. "
                "Resolve the existing command first."
            )

        # ============================================================
        # BUSY DEVICE VALIDATION
        # ============================================================

        if device.busy or device.active_command:
            frappe.throw("Biometric device is busy")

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

        # ============================================================
        # SENSOR CAPACITY VALIDATION
        # ============================================================

        capacity = frappe.utils.cint(device.capacity)

        used_slots = frappe.utils.cint(device.used_slots)

        free_slots = frappe.utils.cint(device.free_slots)

        if capacity <= 1 or capacity > 1024:
            frappe.throw("Unsupported sensor capacity")

        if used_slots < 0 or used_slots > capacity - 1:

            frappe.throw(
                "Invalid sensor slot count. "
                "Synchronization required."
            )

        if free_slots < 0 or free_slots > capacity:
            frappe.throw("Invalid free slot count")

        if free_slots != capacity - used_slots:

            frappe.throw(
                "Sensor capacity count mismatch. "
                "Synchronization required."
            )

        # ============================================================
        # LOAD EXISTING MAPPINGS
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

        mapping_count = len(mappings)

        if mapping_count != used_slots:

            frappe.throw(
                "Fingerprint database count mismatch. "
                "Synchronization required."
            )

        # ============================================================
        # VALIDATE ALL MAPPINGS
        # ============================================================

        occupied_slots = []
        occupied_fingers = []

        employee_mappings = []

        existing_mapping = None

        for mapping in mappings:

            mapped_slot = frappe.utils.cint(
                mapping.slot_id
            )

            if not mapping.employee:

                frappe.throw(
                    "Fingerprint mapping has no employee"
                )

            if mapping.finger not in valid_fingers:

                frappe.throw(
                    "Invalid finger in existing mapping: " +
                    mapping.name
                )

            if mapped_slot <= 0 or mapped_slot >= capacity:

                frappe.throw(
                    "Invalid slot in existing mapping: " +
                    mapping.name
                )

            if mapped_slot in occupied_slots:

                frappe.throw(
                    "Duplicate fingerprint slot detected. "
                    "Synchronization required."
                )

            occupied_slots.append(mapped_slot)

            employee_finger_key = (
                mapping.employee + "|" +
                mapping.finger
            )

            if employee_finger_key in occupied_fingers:

                frappe.throw(
                    "Duplicate employee fingerprint mapping. "
                    "Synchronization required."
                )

            occupied_fingers.append(
                employee_finger_key
            )

            expected_mapping_key = (
                device_id + "|" +
                mapping.employee + "|" +
                mapping.finger
            )

            if mapping.mapping_key != expected_mapping_key:

                frappe.throw(
                    "Invalid mapping key: " +
                    mapping.name
                )

            expected_slot_key = (
                device_id + "|" +
                str(mapped_slot)
            )

            if mapping.slot_key != expected_slot_key:

                frappe.throw(
                    "Invalid slot key: " +
                    mapping.name
                )

            if mapping.employee == employee_id:

                employee_mappings.append(mapping)

                if mapping.finger == finger_name:

                    existing_mapping = mapping

        employee_fingerprint_count = len(
            employee_mappings
        )

        if employee_fingerprint_count > 10:

            frappe.throw(
                "Invalid employee fingerprint count. "
                "Synchronization required."
            )

        # ============================================================
        # INITIALIZE COMMAND VALUES
        # ============================================================

        slot_id = 0

        status_message = "Waiting for biometric device"

        # ============================================================
        # REGISTRATION VALIDATION
        # ============================================================

        if action == "REGISTER":

            if existing_mapping:

                frappe.throw(
                    "Selected finger is already registered "
                    "in slot " +
                    str(existing_mapping.slot_id)
                )

            if employee_fingerprint_count >= 10:

                frappe.throw(
                    "Employee already has ten registered fingerprints"
                )

            usable_capacity = capacity - 1

            available_slots = (
                usable_capacity - used_slots
            )

            if available_slots <= 0:
                frappe.throw("Fingerprint sensor is full")

            available_slot_found = False

            for candidate in range(1, capacity):

                if candidate not in occupied_slots:

                    available_slot_found = True
                    break

            if not available_slot_found:
                frappe.throw("No available fingerprint slot")

            # Actual allocation occurs during command claim.

            slot_id = 0

            status_message = (
                "Waiting for fingerprint registration"
            )

        # ============================================================
        # INDIVIDUAL DELETION VALIDATION
        # ============================================================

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
                    "Invalid fingerprint deletion slot"
                )

            if slot_id not in occupied_slots:

                frappe.throw(
                    "Fingerprint slot is not allocated"
                )

            status_message = (
                "Waiting to delete " +
                finger_name +
                " from slot " +
                str(slot_id)
            )

        # ============================================================
        # EMPLOYEE-WISE DELETION VALIDATION
        # ============================================================

        elif action == "DELETE_ALL_EMPLOYEE":

            if employee_fingerprint_count == 0:

                frappe.throw(
                    "Employee has no registered fingerprints "
                    "on this device"
                )

            target_slots = []

            for mapping in employee_mappings:

                target_slot = frappe.utils.cint(
                    mapping.slot_id
                )

                if target_slot <= 0 or target_slot >= capacity:

                    frappe.throw(
                        "Invalid employee fingerprint slot"
                    )

                if target_slot in target_slots:

                    frappe.throw(
                        "Duplicate employee deletion slot"
                    )

                target_slots.append(target_slot)

            # Slot zero is only a command metadata placeholder.
            # It must never be passed to the sensor for deletion.
            # Actual target slots are determined and verified
            # by the request processing backend.

            slot_id = 0

            finger_name = None

            status_message = (
                "Waiting to delete " +
                str(employee_fingerprint_count) +
                " employee fingerprints"
            )

        # ============================================================
        # INITIALIZE COMMAND DOCUMENT
        # ============================================================

        doc.status = "PENDING"

        doc.employee_name = employee.employee_name

        doc.attendance_device_id = (
            employee.attendance_device_id
        )

        doc.finger = finger_name

        doc.slot_id = slot_id

        doc.requested_by = current_user

        doc.requested_on = now

        doc.last_updated_on = now

        doc.started_on = None

        doc.completed_on = None

        doc.error_message = ""

        doc.status_message = status_message

        # ============================================================
        # END OF BIOMETRIC COMMAND VALIDATION v4.1
        # ============================================================
