import frappe
from frappe.model.document import Document


class BiometricDeviceCommand(Document):
    # Logic lives in the shipped Server Script "Before Insert" event,
    # identical to the working remote implementation.
    pass
