<template>
	<div class="dd">
		<header class="dd-header">
			<h1 class="dd-title">Daily Attendance</h1>
		</header>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

const API = "ds_hrms_changes.api.employee_dashboards";
const date = ref(new Date().toISOString().slice(0, 10));
const data = ref(null);
const loading = ref(false);
const error = ref("");

const filteredEmployees = computed(() => data.value?.employees || []);

const dayParts = computed(() => {
	const value = new Date(`${data.value?.date || new Date().toISOString().slice(0, 10)}T00:00:00`);
	return {
		day: value.getDate(),
		month: value.toLocaleDateString("en", { month: "short" }).toUpperCase(),
		weekday: value.toLocaleDateString("en", { weekday: "long" }),
	};
});

function listUrl(doctype, filters) {
	const slug = String(doctype).toLowerCase().replace(/\s+/g, "-");
	const qs = Object.entries(filters || {})
		.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(typeof v === "object" ? JSON.stringify(v) : v)}`)
		.join("&");
	return `/desk/${slug}${qs ? "?" + qs : ""}`;
}

const dailyMix = computed(() => {
	const k = data.value?.kpis || {};
	const on = data.value?.date;
	const parts = [
		{ label: "Present", value: k.present || 0, color: "#10b981", href: listUrl("Attendance", { attendance_date: on, status: "Present" }) },
		{ label: "On leave", value: k.on_leave || 0, color: "#3b82f6", href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Half day", value: k.half_day || 0, color: "#f59e0b", href: listUrl("Attendance", { attendance_date: on, status: "Half Day" }) },
		{ label: "Absent", value: k.absent || 0, color: "#ef4444", href: listUrl("Attendance", { attendance_date: on, status: "Absent" }) },
		{ label: "Not marked", value: k.not_marked || 0, color: "#94a3b8", href: listUrl("Employee", { status: "Active" }) },
	].filter((part) => part.value > 0);
	const total = Math.max(1, parts.reduce((sum, part) => sum + part.value, 0));
	return parts.map((part) => ({ ...part, pct: Math.round((part.value / total) * 100) }));
});
const dailyMixTotal = computed(() => dailyMix.value.reduce((sum, part) => sum + part.value, 0));
const dailyDonutStyle = computed(() => {
	const total = dailyMixTotal.value || 1;
	let start = 0;
	const parts = dailyMix.value.map((part) => {
		const end = start + (part.value / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const shiftRows = computed(() => {
	const rows = data.value?.shifts || [];
	const max = Math.max(1, ...rows.map((r) => r.count || 0));
	return rows
		.map((r) => ({ name: r.shift, count: r.count, pct: Math.round(((r.count || 0) / max) * 100) }))
		.sort((a, b) => b.count - a.count);
});

const markedCount = computed(
	() => (data.value?.employees || []).filter((r) => !["Not Marked", "Holiday", "Weekly Off"].includes(r.status)).length
);

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ key: "all", label: "Active employees", value: k.total_employees ?? 0, hint: "on this site", color: "#374151" },
		{ key: "present", label: "Present", value: k.present ?? 0, hint: "including WFH", color: "#0f9d58" },
		{ key: "absent", label: "Absent", value: k.absent ?? 0, hint: "marked", color: "#dc2626" },
		{ key: "half_day", label: "Half day", value: k.half_day ?? 0, hint: "marked", color: "#b7791f" },
		{ key: "on_leave", label: "On leave", value: k.on_leave ?? 0, hint: "today", color: "#2563eb" },
		{ key: "on_leave_next_week", label: "On leave next week", value: k.on_leave_next_week ?? 0, hint: "approved leave applications", color: "#60a5fa" },
		{ key: "not_marked", label: "Not marked", value: k.not_marked ?? 0, hint: "no attendance yet", color: "#6b7280" },
		{ key: "late", label: "Late entries", value: k.late_entries ?? 0, hint: "attendance flags", color: "#b45309" },
		{ key: "early", label: "Early exits", value: k.early_exits ?? 0, hint: "attendance flags", color: "#7c3aed" },
		{ key: "holidays", label: "Holiday / weekly off", value: k.holidays ?? 0, hint: "from holiday list", color: "#6b7280" },
		{ key: "requests", label: "Pending requests", value: k.pending_requests ?? 0, hint: "need HR approval", color: "#1d4ed8" },
	];
});

const activeKpi = ref(null);

function showDetail(kpi) {
	activeKpi.value = activeKpi.value?.key === kpi.key ? null : kpi;
}

function showDetailByKey(key) {
	const kpi = kpis.value.find((k) => k.key === key);
	if (kpi) {
		activeKpi.value = kpi;
		window.setTimeout(() => {
			const el = document.querySelector(".dd .dsd-table-wrap");
			el?.scrollIntoView({ behavior: "smooth", block: "center" });
		}, 50);
	}
}

const detailRows = computed(() => {
	const rows = data.value?.employees || [];
	const key = activeKpi.value?.key;
	const employeeRow = (row, status, detail) => ({
		key: `${key}-${row.name}`,
		employee: row.name,
		employee_name: row.employee_name,
		designation: row.designation,
		department: row.department,
		status,
		detail,
		drone: true,
	});
	if (key === "all")
		return rows.map((r) => employeeRow(r, r.status, `${r.check_in || "—"} / ${r.check_out || "—"}`));
	if (key === "present")
		return rows
			.filter((r) => ["Present", "Work From Home"].includes(r.status))
			.map((r) => employeeRow(r, r.status, `${r.in_time || "—"} / ${r.out_time || "—"}`));
	if (key === "absent") return rows.filter((r) => r.status === "Absent").map((r) => employeeRow(r, "Absent", ""));
	if (key === "half_day")
		return rows.filter((r) => r.status === "Half Day").map((r) => employeeRow(r, "Half Day", r.half_day_status || ""));
	if (key === "on_leave")
		return (data.value?.on_leave_today || []).map((l) => ({
			key: `leave-${l.employee}`,
			employee: l.employee,
			employee_name: l.employee_name,
			status: "On Leave",
			detail: `${l.leave_type || "—"} · ${l.source}`,
			doctype: "Leave Application",
			name: l.leave_application,
			drone: !l.leave_application,
		}));
	if (key === "on_leave_next_week")
		return (data.value?.on_leave_next_week || []).map((l) => ({
			key: `next-${l.name}`,
			employee: l.employee,
			employee_name: l.employee_name,
			status: "On Leave",
			detail: `${l.leave_type} · ${formatDate(l.from_date)} – ${formatDate(l.to_date)} · ${l.total_leave_days}d`,
			doctype: "Leave Application",
			name: l.name,
		}));
	if (key === "not_marked") return rows.filter((r) => r.status === "Not Marked").map((r) => employeeRow(r, "Not Marked", ""));
	if (key === "late")
		return rows.filter((r) => r.is_late).map((r) => employeeRow(r, "Present", `In ${r.in_time || "—"}`));
	if (key === "early")
		return rows.filter((r) => r.early_exit).map((r) => employeeRow(r, "Present", `Out ${r.out_time || "—"}`));
	if (key === "holidays") return rows.filter((r) => r.holiday).map((r) => employeeRow(r, r.holiday, ""));
	if (key === "requests")
		return (data.value?.requests || []).map((r) => ({
			key: `req-${r.name}`,
			employee: r.employee,
			employee_name: r.employee_name,
			status: "Pending HR",
			detail: `${r.check_in} – ${r.check_out} · ${r.reason}`,
			doctype: "Manual Attendance CheckIn Request",
			name: r.name,
		}));
	return [];
});

function openDetailRow(row) {
	if (row.doctype && row.name) openDoc(row.doctype, row.name);
	else if (row.drone) openDrone(row.employee);
}

function formatDate(value) {
	if (!value) return "";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
}

function statusBadgeClass(status) {
	return (
		{
			Present: "dsd-badge-green",
			"Work From Home": "dsd-badge-green",
			"Half Day": "dsd-badge-amber",
			"On Leave": "dsd-badge-blue",
			Absent: "dsd-badge-red",
			Holiday: "dsd-badge-gray",
			"Weekly Off": "dsd-badge-gray",
			"Not Marked": "dsd-badge-gray",
		}[status] || "dsd-badge-gray"
	);
}

function initials(name) {
	return String(name || "?")
		.trim()
		.split(/\s+/)
		.slice(0, 2)
		.map((part) => part[0])
		.join("")
		.toUpperCase();
}

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

function openDrone(employee) {
	window.localStorage.setItem("drone_employee", employee);
	window.frappe?.set_route("employee-analytics");
}

async function load() {
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_daily_dashboard`, { date: date.value });
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
}

async function action(request, act) {
	if (!window.confirm(`${act === "approve" ? "Approve" : "Reject"} this request?`)) return;
	await window.frappe.xcall(`${API}.update_request_status`, { name: request.name, action: act });
	await load();
}

onMounted(load);
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.dd {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	padding: 1.25rem;
	color: var(--ink-gray-8, #1f2937);
	font-size: 13px;
}
.dd-header {
	position: sticky;
	top: -1.25rem;
	z-index: 10;
	display: flex;
	flex-wrap: wrap;
	align-items: flex-end;
	justify-content: space-between;
	gap: 1rem;
	margin: -1.25rem 0 1rem;
	padding: 1.25rem 0 0.75rem;
	background: var(--surface-modal, #fff);
	box-shadow: 0 1px 0 var(--outline-gray-3, #e5e7eb);
}
.dd-title {
	font-size: 20px;
	font-weight: 700;
	margin: 0;
}
.dd-subtitle {
	margin: 4px 0 0;
	color: var(--ink-gray-6, #6b7280);
}
.dd-state {
	padding: 3rem;
	text-align: center;
}
.dd-error {
	color: #b91c1c;
}
.dsd-flag-live {
	background: #dcfce7;
	color: #166534;
}
.dd-hero-date-wrap {
	flex: 0 0 auto;
}
.dd-hero-date {
	width: 112px;
	height: 112px;
	border: 4px solid rgb(255 255 255 / 85%);
	border-radius: 50%;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	background: rgb(255 255 255 / 16%);
	box-shadow: 0 10px 24px rgb(2 6 23 / 28%);
}
.dd-hero-date b {
	font-size: 42px;
	line-height: 0.95;
}
.dd-hero-date span {
	font-size: 12px;
	letter-spacing: 0.14em;
	opacity: 0.9;
}
.dd-visual-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
@media (max-width: 768px) {
	.dd {
		padding: 0.75rem;
	}
	.dd-hero-date {
		width: 76px !important;
		height: 76px !important;
	}
	.dd-hero-date b {
		font-size: 26px;
	}
	.dd-hero-date span {
		font-size: 9px;
	}
	.dd-visual-grid {
		grid-template-columns: 1fr;
	}
	.dsd-filters .dsd-date {
		width: 100% !important;
	}
}
</style>
