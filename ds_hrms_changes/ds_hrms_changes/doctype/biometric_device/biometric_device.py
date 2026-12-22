import frappe
from frappe.model.document import Document


class BiometricDevice(Document):
    pass


@frappe.whitelist()
def reset_device(device_id):
    """Clear busy/active_command and fail any stuck command quickly."""

    from ds_hrms_changes.api.biometric import has_biometric_access

    if not has_biometric_access(frappe.session.user):
        frappe.throw("Unauthorized biometric operation")

    if not frappe.db.exists("Biometric Device", device_id):
        frappe.throw("Biometric device not found")

    now = frappe.utils.now_datetime()
    active_statuses = [
        "PROCESSING",
        "SCANNING_FIRST",
        "REMOVE_FINGER",
        "SCANNING_SECOND",
        "STORING",
        "DELETING",
        "SYNC_REQUIRED",
    ]

    stuck = frappe.get_all(
        "Biometric Device Command",
        filters={
            "device": device_id,
            "status": ["in", active_statuses],
        },
        fields=["name"],
        limit_page_length=0,
    )

    for row in stuck:
        frappe.db.set_value(
            "Biometric Device Command",
            row.name,
            {
                "status": "FAILED",
                "error_message": "Device reset by administrator",
                "status_message": "Device reset by administrator",
                "completed_on": now,
                "last_updated_on": now,
            },
        )

    device = frappe.get_doc("Biometric Device", device_id)
    capacity = frappe.utils.cint(device.capacity) or 1000
    used = frappe.utils.cint(device.used_slots)

    frappe.db.set_value(
        "Biometric Device",
        device_id,
        {
            "busy": 0,
            "active_command": None,
            "free_slots": max(0, capacity - used),
        },
    )

    return {
        "success": True,
        "device_id": device_id,
        "cleared_commands": len(stuck),
    }
