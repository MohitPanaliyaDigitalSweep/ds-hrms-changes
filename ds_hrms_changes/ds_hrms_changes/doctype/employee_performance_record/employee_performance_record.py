# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

import frappe
from frappe.model.document import Document


class EmployeePerformanceRecord(Document):
	def validate(self):
		if not 1 <= self.month <= 12:
			frappe.throw("Month must be between 1 and 12")
