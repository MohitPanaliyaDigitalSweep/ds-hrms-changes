frappe.ui.form.on("Biometric Device", {
	refresh(frm) {
		if (frm.is_new()) return;

		frm.add_custom_button(__("Reset Device"), () => {
			frappe.confirm(
				__("Reset device status and clear the active command?"),
				() => {
					frappe
						.xcall(
							"ds_hrms_changes.ds_hrms_changes.doctype.biometric_device.biometric_device.reset_device",
							{ device_id: frm.doc.name }
						)
						.then(() => {
							frappe.show_alert({
								message: __("Device status and active command reset"),
								indicator: "green",
							});
							frm.reload_doc();
						});
				}
			);
		});
	},
});
