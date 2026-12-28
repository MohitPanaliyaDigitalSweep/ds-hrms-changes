// Copyright (c) 2026, Digital Sweep
// Approve/Reject buttons for manual attendance requests, mirroring the
// All Employees dashboard pending-request cards. Server-side enforcement
// (HR or the employee's manager, never self) lives in
// ds_hrms_changes.api.employee_dashboards.update_request_status.
frappe.ui.form.on("Manual Attendance CheckIn Request", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus !== 0) return;
		const can_action =
			frappe.user.has_role("HR Manager") ||
			frappe.user.has_role("HR User") ||
			frappe.user.has_role("System Manager") ||
			frappe.user.has_role("Employee Manager");
		if (!can_action) return;

		const act = (action, label) => {
			frappe.confirm(__("Are you sure you want to {0} this manual attendance request?", [label]), () => {
				frappe
					.xcall("ds_hrms_changes.api.employee_dashboards.update_request_status", {
						name: frm.doc.name,
						action: action,
					})
					.then(() => frm.reload_doc());
			});
		};
		frm.add_custom_button(__("Approve"), () => act("approve", __("approve")));
		frm.add_custom_button(__("Reject"), () => act("reject", __("reject")));
	},
});
