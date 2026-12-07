import json

import frappe
from frappe.model.document import Document

from ds_hrms_changes.api import biometric_protocol as protocol


class BiometricDeviceRequest(Document):
	def before_insert(self):
		try:
			if self.request_type == "POLL":
				response = protocol.command_payload(self.device, claim=True)
			elif self.request_type == "UPDATE":
				response = protocol.update_command(
					self.device, self.command_id, self.status, self.status_message, self.slot_id
				)
			elif self.request_type == "ATTENDANCE":
				response = protocol.attendance(self.device, self.slot_id)
			else:
				response = {"success": False, "error": "Unknown request type"}
			self.response_json = json.dumps(response, default=str)
			self.processed = 1
		except Exception as e:
			self.error_message = str(e)
			self.response_json = json.dumps(
				{"success": False, "accepted": False, "error": str(e)}
			)
			self.processed = 1
