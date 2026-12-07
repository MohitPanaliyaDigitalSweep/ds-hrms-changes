// Biometric Sync test page. Sends a sample log to the device webhook.
frappe.pages["biometric-sync"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "Biometric Sync",
		single_column: true,
	});

	page.main.html(`
		<div class="p-4">
			<p class="text-muted">Test the device webhook and push a sample attendance log into Employee Checkin.</p>
			<div class="row mt-3">
				<div class="col-sm-4">
					<label>Device</label>
					<select class="form-control" id="bio-device"></select>
				</div>
				<div class="col-sm-4">
					<label>Device User ID</label>
					<input class="form-control" id="bio-user" placeholder="e.g. 101">
				</div>
				<div class="col-sm-4">
					<label>Log Type (optional)</label>
					<select class="form-control" id="bio-log-type">
						<option value="">Auto (alternating)</option>
						<option value="IN">IN</option>
						<option value="OUT">OUT</option>
					</select>
				</div>
			</div>
			<div class="row mt-3">
				<div class="col-sm-4">
					<label>Timestamp</label>
					<input class="form-control" id="bio-time" type="datetime-local">
				</div>
			</div>
			<div class="mt-3">
				<button class="btn btn-primary" id="bio-test">Test Connection</button>
				<button class="btn btn-secondary" id="bio-send">Send Sample Log</button>
			</div>
			<pre class="mt-4 p-3 bg-light" id="bio-result" style="min-height:120px"></pre>
		</div>
	`);

	const result = page.main.find("#bio-result");
	const show = (data) => result.text(JSON.stringify(data, null, 2));
	const now = frappe.datetime.now_datetime().slice(0, 16);
	page.main.find("#bio-time").val(now);

	frappe.xcall("frappe.client.get_list", {
		doctype: "Biometric Device",
		filters: { is_active: 1 },
		fields: ["name", "device_name", "device_code"],
		limit_page_length: 100,
	}).then((devices) => {
		const select = page.main.find("#bio-device");
		devices.forEach((d) => select.append(`<option value="${d.device_code}">${d.device_name}</option>`));
	});

	page.main.find("#bio-test").on("click", () => {
		frappe.xcall("ds_hrms_changes.api.biometric.test_device", {
			device_code: page.main.find("#bio-device").val(),
		}).then(show);
	});

	page.main.find("#bio-send").on("click", () => {
		const payload = {
			device_code: page.main.find("#bio-device").val(),
			logs: [
				{
					user_id: page.main.find("#bio-user").val(),
					timestamp: page.main.find("#bio-time").val().replace("T", " ") + ":00",
					log_type: page.main.find("#bio-log-type").val() || null,
				},
			],
		};
		frappe.xcall("ds_hrms_changes.api.biometric.receive_logs", payload).then(show);
	});
};
