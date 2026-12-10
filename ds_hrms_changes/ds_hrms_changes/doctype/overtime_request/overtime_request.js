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
			"hr_decision",
			"hr_remarks",
			"created_automatically",
			"employee_checkin",
			"amended_from",
		];
		if (!hr) {
			// Everything except Reason is read-only for employees; the server
			// enforces the same rule, so never rewrite values client-side.
			employeeFields.forEach((field) => frm.set_df_property(field, "read_only", 1));
			frm.set_df_property("reason", "read_only", 0);
		}
		// Reason is mandatory for everyone; HR Remarks are mandatory for HR.
		// (The server enforces the same rules at decision/submit time, since
		// auto-created drafts legitimately start without a reason.)
		frm.set_df_property("reason", "reqd", frm.doc.docstatus === 0 ? 1 : 0);
		frm.set_df_property("hr_remarks", "reqd", hr && frm.doc.docstatus === 0 ? 1 : 0);
	},
});
