// Copyright (c) 2026, Digital Sweep
// License: MIT. See license.txt

frappe.ui.form.on("Leave Application", {
	refresh(frm) {
		const is_hr =
			frappe.user.has_role("HR Manager") ||
			frappe.user.has_role("HR User") ||
			frappe.user.has_role("System Manager");
		const can_action =
			!frm.is_new() &&
			frm.doc.docstatus === 0 &&
			frm.doc.status === "Open" &&
			(frm.doc.leave_approver === frappe.session.user || is_hr);
		if (!can_action) return;

		const act = (action, label) => {
			frappe.confirm(__("Are you sure you want to {0} this leave application?", [label]), () => {
				frappe
					.xcall("ds_hrms_changes.api.leave_actions.set_leave_status", {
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
