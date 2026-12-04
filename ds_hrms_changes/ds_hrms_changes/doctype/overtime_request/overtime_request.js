// Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
// License: MIT. See LICENSE

frappe.ui.form.on("Overtime Request", {
	setup(frm) {
		frm.set_query("employee", () => ({ filters: { status: "Active" } }));
	},

	refresh(frm) {
		const hr =
			frappe.user.has_role("HR Manager") ||
			frappe.user.has_role("HR User") ||
			frappe.user.has_role("System Manager");
		frm.set_df_property("hr_decision", "read_only", !hr);
		frm.set_df_property("hr_remarks", "read_only", !hr);
		frm.set_df_property("status", "hidden", frm.is_new());
		if (!hr && frm.doc.hr_decision && frm.doc.hr_decision !== "Pending") {
			frm.set_value("hr_decision", "Pending");
		}
	},
});
