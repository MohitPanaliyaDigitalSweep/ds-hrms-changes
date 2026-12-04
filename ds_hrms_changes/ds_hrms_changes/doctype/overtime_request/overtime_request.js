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
		const employeeFields = [
			"employee",
			"employee_name",
			"department",
			"company",
			"date",
			"shift",
			"shift_end",
			"check_out",
			"threshold_minutes",
			"overtime_minutes",
			"overtime_hours",
			"explanation",
			"hr_decision",
			"hr_remarks",
			"status",
			"created_automatically",
			"employee_checkin",
			"amended_from",
		];
		if (!hr) {
			employeeFields.forEach((field) => frm.set_df_property(field, "read_only", 1));
			frm.set_df_property("reason", "read_only", 0);
			if (frm.doc.hr_decision && frm.doc.hr_decision !== "Pending") {
				frm.set_value("hr_decision", "Pending");
			}
		}
		frm.set_df_property("status", "hidden", frm.is_new());
	},
});
