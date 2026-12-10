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
			<div class="ae-filters">
				<input
					v-model="search"
					type="text"
					class="ae-input ae-search"
					placeholder="Search name, ID, designation or department"
				/>
				<select v-model="department" class="ae-input">
					<option value="">All departments</option>
					<option v-for="dept in departments" :key="dept" :value="dept">
						{{ dept }}
					</option>
				</select>
				<Button @click="load" :loading="loading">Refresh</Button>
			</div>
		</header>

		<div v-if="loading && !data" class="ae-state"><LoadingIndicator /></div>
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
					<Button variant="outline" @click="load">Refresh</Button>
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

			<div class="ae-visual-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Today's status mix</h3>
					<div class="ae-mix">
						<div class="dsd-donut" :style="{ background: allDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ allMixTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="ae-mix-legend">
							<div v-for="part in allMix" :key="part.label" class="ae-mix-row">
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span><b>{{ part.value }}</b>
							</div>
						</div>
					</div>
				</section>
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Leave overview</h3>
					<div class="ae-leave-summary">
						<div class="ae-leave-stat">
							<span>Average balance</span><b>{{ data.kpis?.avg_leave_balance ?? 0 }}</b>
						</div>
						<div class="ae-leave-stat">
							<span>On leave</span><b>{{ data.kpis?.on_leave ?? 0 }}</b>
						</div>
						<div class="ae-leave-stat">
							<span>Next 7 days</span><b>{{ data.kpis?.on_leave_next_week ?? 0 }}</b>
						</div>
					</div>
				</section>
			</div>

			<section class="ae-section">
				<h2 class="ae-section-title">All statistics · {{ formatDate(data.date) }}</h2>
				<div class="ae-kpi-grid">
					<div v-for="kpi in kpis" :key="kpi.label" class="ae-card ae-kpi">
						<div class="ae-kpi-label">{{ kpi.label }}</div>
						<div class="ae-kpi-value" :style="{ color: kpi.color }">
							{{ kpi.value }}
						</div>
						<div class="ae-kpi-hint">{{ kpi.hint }}</div>
					</div>
				</div>
			</section>
			<div class="ae-card ae-table-wrap">
				<table class="ae-table">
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
							class="ae-row"
							@click="openDrone(emp.name)"
						>
							<td>
								<div class="ae-employee">
									<Avatar
										:image="emp.image"
										:label="emp.employee_name"
										size="sm"
									/>
									<span>
										{{ emp.employee_name }}
										<span class="ae-muted">{{ emp.name }}</span>
									</span>
								</div>
							</td>
							<td>{{ emp.designation }}</td>
							<td>{{ emp.department }}</td>
							<td>
								<Badge
									variant="subtle"
									:theme="emp.status === 'Active' ? 'green' : 'gray'"
									>{{ emp.status }}</Badge
								>
							</td>
							<td>{{ emp.reports_to || "—" }}</td>
							<td>{{ formatDate(emp.date_of_joining) }}</td>
							<td>{{ emp.shift || "—" }}</td>
							<td>
								<Badge
									variant="subtle"
									:theme="statusTheme(emp.attendance_status)"
								>
									{{ emp.attendance_status }}
								</Badge>
								<span v-if="emp.late_entry" class="ae-flag ae-flag-late"
									>Late</span
								>
								<span v-if="emp.early_exit" class="ae-flag ae-flag-early"
									>Early</span
								>
							</td>
							<td>{{ shortTime(emp.in_time) }} / {{ shortTime(emp.out_time) }}</td>
							<td>{{ shortTime(emp.check_in) }} / {{ shortTime(emp.check_out) }}</td>
							<td :title="leaveTitle(emp.leave)">
								<b>{{ emp.leave?.total ?? 0 }}</b> days left
								<span v-if="emp.leave_type" class="ae-muted">{{
									emp.leave_type
								}}</span>
							</td>
							<td>
								<Button variant="ghost" @click.stop="openDrone(emp.name)"
									>Drone view</Button
								>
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
import { Avatar, Badge, Button, LoadingIndicator } from "frappe-ui";

const API = "ds_hrms_changes.api.employee_dashboards";
const search = ref("");
const department = ref("");
const data = ref(null);
const loading = ref(false);
const error = ref("");

const departments = computed(() =>
	[...new Set((data.value?.employees || []).map((e) => e.department).filter(Boolean))].sort()
);

const filtered = computed(() => {
	const term = search.value.trim().toLowerCase();
	const dept = department.value;
	return (data.value?.employees || []).filter((emp) => {
		if (dept && emp.department !== dept) return false;
		if (!term) return true;
		return [emp.employee_name, emp.name, emp.designation, emp.department].some((value) =>
			String(value || "")
				.toLowerCase()
				.includes(term)
		);
	});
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

function statusTheme(status) {
	return (
		{
			Present: "green",
			"Work From Home": "green",
			"Half Day": "orange",
			"On Leave": "blue",
			Absent: "red",
			Holiday: "gray",
			"Weekly Off": "gray",
			"Not Marked": "gray",
		}[status] || "gray"
	);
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
.ae-hero-icon-wrap {
	flex: 0 0 auto;
}
.ae-hero-icon {
	width: 112px;
	height: 112px;
	border: 4px solid rgb(255 255 255 / 85%);
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34px;
	font-weight: 700;
	background: rgb(255 255 255 / 16%);
	box-shadow: 0 10px 24px rgb(2 6 23 / 28%);
}
.ae-visual-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
.ae-mix {
	display: flex;
	align-items: center;
	gap: 1rem;
}
.ae-mix-legend {
	flex: 1;
	min-width: 0;
	font-size: 11px;
}
.ae-mix-row {
	display: flex;
	align-items: center;
	gap: 6px;
	margin-bottom: 4px;
}
.ae-mix-row i {
	width: 9px;
	height: 9px;
	border-radius: 2px;
}
.ae-mix-row span {
	flex: 1;
}
.ae-leave-summary {
	display: flex;
	flex-wrap: wrap;
	gap: 0.75rem;
}
.ae-leave-stat {
	flex: 1;
	min-width: 90px;
	border-radius: 10px;
	padding: 0.75rem;
	background: var(--surface-gray-2, #f8fafc);
}
.ae-leave-stat span {
	display: block;
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.ae-leave-stat b {
	font-size: 24px;
}
.ae {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	padding: 1.25rem;
	color: var(--ink-gray-8, #1f2937);
	font-size: 13px;
}
.ae-header {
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
.ae-title {
	font-size: 20px;
	font-weight: 700;
	margin: 0;
}
.ae-subtitle {
	margin: 4px 0 0;
	color: var(--ink-gray-6, #6b7280);
}
.ae-filters {
	display: flex;
	flex-wrap: wrap;
	gap: 0.5rem;
}
.ae-input {
	height: 30px;
	padding: 0 8px;
	border: 1px solid var(--outline-gray-4, #d1d5db);
	border-radius: 6px;
	background: var(--surface-modal, #fff);
	color: inherit;
}
.ae-search {
	width: 300px;
}
.ae-section {
	margin-bottom: 1rem;
}
.ae-section-title {
	font-size: 15px;
	font-weight: 700;
	margin: 0 0 0.5rem;
}
.ae-kpi-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
	gap: 0.75rem;
}
.ae-kpi {
	padding: 0.75rem;
}
.ae-kpi-label {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
}
.ae-kpi-value {
	font-size: 22px;
	font-weight: 700;
	margin: 3px 0;
}
.ae-kpi-hint {
	color: var(--ink-gray-6, #6b7280);
	font-size: 10px;
}
.ae-state {
	padding: 3rem;
	text-align: center;
}
.ae-error {
	color: #b91c1c;
}
.ae-card {
	background: var(--surface-modal, #fff);
	border: 1px solid var(--outline-gray-3, #e5e7eb);
	border-radius: 10px;
}
.ae-table-wrap {
	overflow-x: auto;
}
.ae-table {
	width: 100%;
	border-collapse: collapse;
	font-size: 12px;
}
.ae-table th,
.ae-table td {
	padding: 8px 10px;
	text-align: left;
	vertical-align: middle;
	white-space: nowrap;
	box-sizing: border-box;
}
.ae-table th {
	border-bottom: 1px solid var(--outline-gray-3, #e5e7eb);
}
/* An inset line draws at exactly the same height in every cell, including the
   Employee cell whose contents are a flex row. */
.ae-table tbody td {
	height: 44px;
	border-bottom: 0 !important;
	box-shadow: inset 0 -1px 0 var(--outline-gray-3, #e5e7eb);
}
.ae-table th {
	position: sticky;
	top: 0;
	background: var(--surface-gray-2, #f9fafb);
	z-index: 1;
}
.ae-row {
	cursor: pointer;
}
.ae-row:hover {
	background: var(--surface-gray-2, #f9fafb);
}
.ae-employee {
	display: flex;
	align-items: center;
	gap: 0.5rem;
}
.ae-muted {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
}
.ae-flag {
	display: inline-block;
	margin-left: 4px;
	padding: 2px 6px;
	border-radius: 999px;
	font-size: 10px;
}
.ae-flag-late {
	background: #fef3c7;
	color: #92400e;
}
.ae-flag-early {
	background: #ede9fe;
	color: #6d28d9;
}
</style>
