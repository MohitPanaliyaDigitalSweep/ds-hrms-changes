<template>
	<div class="ae">
		<header class="ae-header">
			<div>
				<h1 class="ae-title">All Employees Dashboard</h1>
				<p class="ae-subtitle">
					Every active employee's details, today's attendance and leave balance in one
					view
				</p>
			</div>
			<div class="dsd-filters">
				<label class="dsd-label" for="ae-department">Department</label>
				<select id="ae-department" v-model="department" class="dsd-select">
					<option v-for="opt in departmentOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<button class="dsd-btn" :disabled="loading" @click="load">{{ loading ? "Refreshing…" : "Refresh" }}</button>
			</div>
		</header>

		<div v-if="loading && !data" class="dsd-spinner-wrap"><div class="dsd-spinner"></div><span>Loading…</span></div>
		<div v-else-if="error" class="ae-state ae-error">{{ error }}</div>

		<template v-else-if="data">
			<section class="dsd-hero">
				<div class="dsd-hero-art" aria-hidden="true"></div>
				<div class="ae-hero-icon-wrap">
					<div class="ae-hero-icon">{{ data.kpis?.total_employees ?? 0 }}</div>
				</div>
				<div class="dsd-hero-info">
					<div class="dsd-hero-eyebrow">WORKFORCE SNAPSHOT</div>
					<div class="dsd-hero-name-row">
						<h2 class="dsd-hero-name">All Employees</h2>
					</div>
					<div class="dsd-hero-role">
						Attendance, leave and profile details · {{ formatDate(data.date) }}
					</div>
					<div class="dsd-hero-chips">
						<span class="dsd-chip">{{ data.kpis?.present ?? 0 }} present</span>
						<span class="dsd-chip">{{ data.kpis?.on_leave ?? 0 }} on leave</span>
						<span class="dsd-chip">{{ data.kpis?.departments ?? 0 }} departments</span>
						<span class="dsd-chip dsd-chip-accent">{{ filtered.length }} shown</span>
					</div>
				</div>
				<div class="dsd-hero-actions">
					<button class="dsd-btn" @click="load">Refresh</button>
				</div>
			</section>

			<section class="dsd-spotlight">
				<div v-for="stat in allSpotlight" :key="stat.label" class="dsd-spot">
					<div class="dsd-spot-top">
						<span class="dsd-spot-icon" :style="{ background: stat.tint, color: stat.color }">{{ stat.mark }}</span>
						<span class="dsd-spot-label">{{ stat.label }}</span>
					</div>
					<div class="dsd-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="dsd-spot-hint">{{ stat.hint }}</div>
				</div>
			</section>

			<div class="dsd-visual-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Today's status mix</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: allDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ allMixTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<div v-for="part in allMix" :key="part.label" class="dsd-mix-row">
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span><b>{{ part.value }}</b>
							</div>
						</div>
					</div>
				</section>
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Leave overview</h3>
					<div class="dsd-upcoming">
						<div class="dsd-upcoming-stat">
							<span>Average balance</span><b>{{ data.kpis?.avg_leave_balance ?? 0 }}</b>
						</div>
						<div class="dsd-upcoming-stat">
							<span>On leave</span><b>{{ data.kpis?.on_leave ?? 0 }}</b>
						</div>
						<div class="dsd-upcoming-stat">
							<span>Next 7 days</span><b>{{ data.kpis?.on_leave_next_week ?? 0 }}</b>
						</div>
					</div>
				</section>
			</div>

			<section class="dsd-section">
				<h2 class="dsd-section-title">All statistics · {{ formatDate(data.date) }}</h2>
				<div class="dsd-kpis">
					<div v-for="kpi in kpis" :key="kpi.label" class="dsd-kpi">
						<div class="dsd-kpi-label">{{ kpi.label }}</div>
						<div class="dsd-kpi-value" :style="{ color: kpi.color }">
							{{ kpi.value }}
						</div>
						<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
					</div>
				</div>
			</section>
			<div class="dsd-panel dsd-table-wrap">
				<table class="dsd-table">
					<thead>
						<tr>
							<th>Employee</th>
							<th>Designation</th>
							<th>Department</th>
							<th>Status</th>
							<th>Reports to</th>
							<th>Joined</th>
							<th>Shift</th>
							<th>Today's state</th>
							<th>Att. in / out</th>
							<th>Check-in log</th>
							<th>Leave balance</th>
							<th></th>
						</tr>
					</thead>
					<tbody>
						<tr
							v-for="emp in filtered"
							:key="emp.name"
							class="dsd-row-clickable"
							@click="openDrone(emp.name)"
						>
							<td>
								<div class="dsd-emp-cell">
									<span class="dsd-avatar-sm"><img v-if="emp.image" :src="emp.image" :alt="emp.employee_name" /><span v-else>{{ initials(emp.employee_name) }}</span></span>
									<span>
										{{ emp.employee_name }}
										<span class="dsd-muted">{{ emp.name }}</span>
									</span>
								</div>
							</td>
							<td>{{ emp.designation }}</td>
							<td>{{ emp.department }}</td>
							<td>
								<span class="dsd-badge" :class="emp.status === 'Active' ? 'dsd-badge-green' : 'dsd-badge-gray'">{{ emp.status }}</span>
							</td>
							<td>{{ emp.reports_to || "—" }}</td>
							<td>{{ formatDate(emp.date_of_joining) }}</td>
							<td>{{ emp.shift || "—" }}</td>
							<td>
								<span class="dsd-badge" :class="statusBadgeClass(emp.attendance_status)">{{ emp.attendance_status }}</span>
								<span v-if="emp.late_entry" class="dsd-flag dsd-flag-late"
									>Late</span
								>
								<span v-if="emp.early_exit" class="dsd-flag dsd-flag-early"
									>Early</span
								>
							</td>
							<td>{{ shortTime(emp.in_time) }} / {{ shortTime(emp.out_time) }}</td>
							<td>{{ shortTime(emp.check_in) }} / {{ shortTime(emp.check_out) }}</td>
							<td :title="leaveTitle(emp.leave)">
								<b>{{ emp.leave?.total ?? 0 }}</b> days left
								<span v-if="emp.leave_type" class="dsd-muted">{{
									emp.leave_type
								}}</span>
							</td>
							<td>
								<button class="dsd-btn dsd-btn-ghost" @click.stop="openDrone(emp.name)">Drone view</button>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
// Custom-only report: no frappe-ui components.

const API = "ds_hrms_changes.api.employee_dashboards";
const department = ref("");
const data = ref(null);
const loading = ref(false);
const error = ref("");

const departments = computed(() =>
	[...new Set((data.value?.employees || []).map((e) => e.department).filter(Boolean))].sort()
);
const departmentOptions = computed(() => [
	{ label: "All departments", value: "" },
	...departments.value.map((dept) => ({ label: dept, value: dept })),
]);

const filtered = computed(() => {
	const dept = department.value;
	return (data.value?.employees || []).filter((emp) => !dept || emp.department === dept);
});

const allSpotlight = computed(() => {
	const k = data.value?.kpis || {};
	const total = k.total_employees || 1;
	const rate = Math.round(((k.present || 0) / total) * 100);
	return [
		{ label: "Attendance", value: `${rate}%`, hint: "of active employees", mark: "✓", color: "#047857", tint: "#d1fae5" },
		{ label: "Present", value: k.present ?? 0, hint: `${k.half_day ?? 0} half day`, mark: "◉", color: "#0f766e", tint: "#ccfbf1" },
		{ label: "On leave", value: k.on_leave ?? 0, hint: `${k.on_leave_next_week ?? 0} next week`, mark: "✈", color: "#7c3aed", tint: "#ede9fe" },
		{ label: "Not marked", value: k.not_marked ?? 0, hint: "no attendance yet", mark: "◌", color: "#b45309", tint: "#fef3c7" },
		{ label: "Departments", value: k.departments ?? 0, hint: "across the site", mark: "◫", color: "#1d4ed8", tint: "#dbeafe" },
		{ label: "Avg leave", value: k.avg_leave_balance ?? 0, hint: "days per employee", mark: "＋", color: "#be123c", tint: "#ffe4e6" },
	];
});

const allMix = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Present", value: k.present || 0, color: "#10b981" },
		{ label: "On leave", value: k.on_leave || 0, color: "#3b82f6" },
		{ label: "Half day", value: k.half_day || 0, color: "#f59e0b" },
		{ label: "Absent", value: k.absent || 0, color: "#ef4444" },
		{ label: "Not marked", value: k.not_marked || 0, color: "#94a3b8" },
	].filter((part) => part.value > 0);
});
const allMixTotal = computed(() => allMix.value.reduce((sum, part) => sum + part.value, 0));
const allDonutStyle = computed(() => {
	const total = allMixTotal.value || 1;
	let start = 0;
	const parts = allMix.value.map((part) => {
		const end = start + (part.value / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Employees", value: k.total_employees ?? 0, hint: "active", color: "#374151" },
		{
			label: "Present today",
			value: k.present ?? 0,
			hint: "including WFH",
			color: "#0f9d58",
		},
		{
			label: "On leave",
			value: k.on_leave ?? 0,
			hint: "today",
			color: "#2563eb",
		},
		{ label: "Absent", value: k.absent ?? 0, hint: "marked", color: "#dc2626" },
		{
			label: "Not marked",
			value: k.not_marked ?? 0,
			hint: "no attendance yet",
			color: "#6b7280",
		},
		{
			label: "Half day",
			value: k.half_day ?? 0,
			hint: "marked",
			color: "#b7791f",
		},
		{
			label: "Late entries",
			value: k.late_entries ?? 0,
			hint: "attendance flags",
			color: "#b45309",
		},
		{
			label: "Early exits",
			value: k.early_exits ?? 0,
			hint: "attendance flags",
			color: "#7c3aed",
		},
		{
			label: "Departments",
			value: k.departments ?? 0,
			hint: "with active employees",
			color: "#1d4ed8",
		},
		{
			label: "Avg leave balance",
			value: k.avg_leave_balance ?? 0,
			hint: "days per employee",
			color: "#0f766e",
		},
	];
});

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
}

function leaveTitle(leave) {
	if (!leave?.by_type) return "No leave allocation";
	return Object.entries(leave.by_type)
		.map(([type, balance]) => `${type}: ${balance}`)
		.join("\n");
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

function openDrone(employee) {
	window.localStorage.setItem("drone_employee", employee);
	window.frappe?.set_route("dashboard-view", "Employee Drone View");
}

async function load() {
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_all_employees_dashboard`);
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
}

onMounted(load);
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.ae-hero-icon-wrap { flex: 0 0 auto; }
.ae-hero-icon {
	width: 112px; height: 112px;
	border: 4px solid rgb(255 255 255 / 85%);
	border-radius: 50%;
	display: flex; align-items: center; justify-content: center;
	font-size: 34px; font-weight: 700;
	background: rgb(255 255 255 / 16%);
	box-shadow: 0 10px 24px rgb(2 6 23 / 28%);
}
.ae {
	box-sizing: border-box; height: 100%; min-height: 0;
	overflow-y: auto; overscroll-behavior: contain;
	padding: 1.25rem; color: var(--ink-gray-8, #1f2937); font-size: 13px;
}
.ae-header {
	position: sticky; top: -1.25rem; z-index: 10;
	display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between;
	gap: 1rem; margin: -1.25rem 0 1rem; padding: 1.25rem 0 0.75rem;
	background: var(--surface-modal, #fff);
	box-shadow: 0 1px 0 var(--outline-gray-3, #e5e7eb);
}
.ae-title { font-size: 20px; font-weight: 700; margin: 0; }
.ae-subtitle { margin: 4px 0 0; color: var(--ink-gray-6, #6b7280); }
.ae-state { padding: 3rem; text-align: center; }
.ae-error { color: #b91c1c; }
.ae-table tbody td {
	height: 44px;
	border-bottom: 0 !important;
	box-shadow: inset 0 -1px 0 var(--outline-gray-3, #e5e7eb);
}
@media (max-width: 768px) {
	.ae { padding: 0.75rem; }
	.ae-hero-icon { width: 76px !important; height: 76px !important; font-size: 24px; }
	.dsd-filters .dsd-select { width: 100% !important; }
	.dsd-kpis { grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)) !important; }
	.dsd-visual-grid { grid-template-columns: 1fr; }
}
</style>
