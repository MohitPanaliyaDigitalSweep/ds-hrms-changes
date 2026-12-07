import frappe
from frappe.model.document import Document


class BiometricDevice(Document):
	def before_insert(self):
		if not self.secret_key:
			self.secret_key = frappe.generate_hash(length=24)
