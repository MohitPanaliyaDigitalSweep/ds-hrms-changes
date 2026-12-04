// Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
// License: MIT. See LICENSE

frappe.ui.form.on("Manual Attendance CheckIn Request", {
	setup(frm) {
		frm.set_query("employee", () => ({
			filters: { status: "Active" },
		}));
	},

	refresh(frm) {
		frm.set_df_property(
			"override_monthly_limit",
			"read_only",
			!(
				frappe.user.has_role("HR Manager") ||
				frappe.user.has_role("HR User") ||
				frappe.user.has_role("System Manager")
			)
		);
		frm.set_df_property("status", "hidden", frm.is_new());
		frm.set_df_property("attendance", "hidden", frm.is_new());
		update_quota(frm);
	},

	employee(frm) {
		update_quota(frm);
	},

	date(frm) {
		update_quota(frm);
	},

	after_save(frm) {
		update_quota(frm);
	},
});

function update_quota(frm) {
	if (!frm.doc.employee) return;
	frappe
		.xcall("ds_hrms_changes.api.manual_attendance.get_quota", {
			employee: frm.doc.employee,
			date: frm.doc.date || null,
		})
		.then((quota) => {
			frm.set_df_property(
				"date",
				"description",
				__("{0} of {1} monthly manual requests used · {2} remaining", [
					quota.used,
					quota.limit,
					quota.remaining,
				])
			);
		});
}
