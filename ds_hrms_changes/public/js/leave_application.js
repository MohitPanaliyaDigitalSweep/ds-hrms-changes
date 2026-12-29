// Copyright (c) 2026, Digital Sweep
// License: MIT. See license.txt

// Hide "Compensatory Leave Requests" from Leaves Dashboard
// This runs on page load and hides the button if on the leaves dashboard
setTimeout(() => {
	// Check if we're on the Leaves Dashboard page
	// The leaves dashboard typically has "Leave" in the page title or specific elements
	const leaveButtons = document.querySelectorAll('button, a');
	leaveButtons.forEach(el => {
		if (el.textContent && el.textContent.trim().includes('Compensatory Leave Requests')) {
			el.style.display = 'none';
		}
	});
}, 1000);

frappe.ui.form.on("Leave Application", {
	refresh(frm) {
		// Employees have no Leave Type read; serve the picker from our API.
		frm.set_query("leave_type", () => ({
			query: "ds_hrms_changes.api.leave_actions.get_leave_type_options",
		}));
		const is_hr =
			frappe.user.has_role("HR Manager") ||
			frappe.user.has_role("HR User") ||
			frappe.user.has_role("System Manager");

		// Flow: employees only Save a leave application; HR submits it.
		// Clearing the client submit permission stops the toolbar from ever
		// rendering Submit (including on dirty-state re-renders), and the
		// primary action is pinned to Save for already-saved drafts.
		if (!is_hr && frm.perm && frm.perm[0]) {
			frm.perm[0].submit = 0;
			if (!frm.is_new() && frm.doc.docstatus === 0) {
				frm.page.set_primary_action(__("Save"), () => {
					frm.save();
				});
			}
		}

		const can_action =
			!frm.is_new() &&
			frm.doc.docstatus === 0 &&
			frm.doc.status === "Open" &&
			(frm.doc.leave_approver === frappe.session.user || is_hr || frappe.user.has_role("Employee Manager"));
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
