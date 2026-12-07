// Biometric Sync test page — management APIs (System Manager only).
// Device-only APIs (heartbeat, get_command, request insert) must be called by
// the device token, not from the desk.
frappe.pages["biometric-sync"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "Biometric Sync",
		single_column: true,
	});

	page.main.html(`
		<div class="p-4">
			<p class="text-muted">
				Device status and fingerprint management for the ported biometric
				protocol. Device-side APIs are used by the ESP32 itself.
			</p>
			<div class="row mt-3">
				<div class="col-sm-4">
					<label>Device</label>
					<select class="form-control" id="bio-device"></select>
				</div>
				<div class="col-sm-4">
					<label>Employee (for fingerprints)</label>
					<input class="form-control" id="bio-employee" placeholder="e.g. DS-2022-011">
				</div>
			</div>
			<div class="mt-3">
				<button class="btn btn-primary" id="bio-status">Device Status</button>
				<button class="btn btn-secondary" id="bio-fingers">Fingerprints</button>
			</div>
			<pre class="mt-4 p-3 bg-light" id="bio-result" style="min-height:140px"></pre>
		</div>
	`);

	const result = page.main.find("#bio-result");
	const show = (data) => result.text(JSON.stringify(data, null, 2));
	const device = () => page.main.find("#bio-device").val();

	frappe.xcall("frappe.client.get_list", {
		doctype: "Biometric Device",
		filters: { enabled: 1 },
		fields: ["name", "device_name"],
		limit_page_length: 100,
	}).then((devices) => {
		const select = page.main.find("#bio-device");
		devices.forEach((d) => select.append(`<option value="${d.name}">${d.device_name || d.name}</option>`));
	});

	page.main.find("#bio-status").on("click", () => {
		frappe.xcall("ds_hrms_changes.api.biometric.biometric_get_device_status", {
			device_id: device(),
		}).then(show);
	});

	page.main.find("#bio-fingers").on("click", () => {
		frappe.xcall("ds_hrms_changes.api.biometric.biometric_get_fingerprints", {
			device_id: device(),
			employee_id: page.main.find("#bio-employee").val(),
		}).then(show);
	});
};
