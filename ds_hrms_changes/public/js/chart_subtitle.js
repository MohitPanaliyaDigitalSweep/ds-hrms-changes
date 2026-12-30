// Hide the "Last synced …" caption on this app's workspace charts, even
// for chart docs/blocks cached in the browser (client cache) that still
// carry an old last_synced_on stamp. The stamp is also cleared
// server-side (api/chart_patch.py); this is the belt-and-braces layer.
// Stock charts are untouched.
(() => {
	const OURS = new Set([
		"Attendance by Month",
		"Attendance by Status",
		"Salary Slips by Month",
		"Goals by Status",
		"Leave Applications by Month",
	]);

	function clean(root) {
		if (!root || !root.querySelectorAll) return;
		root.querySelectorAll(".widget-subtitle").forEach((el) => {
			const wrap = el.closest("[chart_name], .widget[data-widget-name]");
			const name =
				wrap?.getAttribute("chart_name") || wrap?.getAttribute("data-widget-name");
			if (name && OURS.has(name) && el.textContent !== "") {
				el.textContent = "";
			}
		});
	}

	function start() {
		clean(document);
		const observer = new MutationObserver(() => clean(document));
		if (document.body) {
			observer.observe(document.body, { childList: true, subtree: true });
		}
	}

	if (document.readyState === "loading") {
		document.addEventListener("DOMContentLoaded", start);
	} else {
		start();
	}
})();
