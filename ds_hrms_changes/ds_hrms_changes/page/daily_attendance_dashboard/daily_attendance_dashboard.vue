<template>
	<div class="dd">
		<header class="dd-header">
			<div>
				<h1 class="dd-title">Daily Attendance Dashboard</h1>
				<p class="dd-subtitle">
					A single-day view of every employee's attendance and check-ins
				</p>
			</div>
			<div class="dd-filters">
				<label class="dd-label" for="dd-date">Date</label>
				<input id="dd-date" v-model="date" type="date" class="dd-input" @change="load" />
				<input
					v-model="search"
					type="text"
					class="dd-input dd-search"
					placeholder="Search employee, designation or department"
				/>
				<Button @click="load" :loading="loading">Refresh</Button>
			</div>
		</header>

		<div v-if="loading && !data" class="dd-state"><LoadingIndicator /></div>
		<div v-else-if="error" class="dd-state dd-error">{{ error }}</div>

		<template v-else-if="data">
			<section class="dsd-hero">
				<div class="dsd-hero-art" aria-hidden="true"></div>
				<div class="dd-hero-date-wrap">
					<div class="dd-hero-date">
						<b>{{ dayParts.day }}</b>
						<span>{{ dayParts.month }}</span>
					</div>
				</div>
				<div class="dsd-hero-info">
					<div class="dsd-hero-eyebrow">DAILY ATTENDANCE</div>
					<div class="dsd-hero-name-row">
						<h2 class="dsd-hero-name">{{ dayParts.weekday }}, {{ formatDate(data.date) }}</h2>
					</div>
					<div class="dsd-hero-role">
						Attendance snapshot across {{ data.kpis?.total_employees ?? 0 }} active employees
					</div>
					<div class="dsd-hero-chips">
						<span class="dsd-chip">{{ data.kpis?.present ?? 0 }} present</span>
						<span class="dsd-chip">{{ data.kpis?.on_leave ?? 0 }} on leave</span>
						<span class="dsd-chip">{{ data.kpis?.not_marked ?? 0 }} not marked</span>
						<span class="dsd-chip dsd-chip-accent">{{ data.shifts?.length ?? 0 }} shifts</span>
					</div>
				</div>
				<div class="dsd-hero-actions">
					<Button variant="outline" @click="load">Refresh</Button>
				</div>
			</section>

			<section class="dsd-spotlight">
				<div v-for="stat in dailySpotlight" :key="stat.label" class="dsd-spot">
					<div class="dsd-spot-top">
						<span class="dsd-spot-icon" :style="{ background: stat.tint, color: stat.color }">{{ stat.mark }}</span>
						<span class="dsd-spot-label">{{ stat.label }}</span>
					</div>
					<div class="dsd-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="dsd-spot-hint">{{ stat.hint }}</div>
				</div>
			</section>

			<div class="dd-visual-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Today's status mix</h3>
					<div class="dd-mix">
						<div class="dsd-donut" :style="{ background: dailyDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ dailyMixTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dd-mix-legend">
							<div v-for="part in dailyMix" :key="part.label" class="dd-mix-row">
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span><b>{{ part.value }}</b>
							</div>
						</div>
					</div>
				</section>
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Upcoming leave</h3>
					<div class="dd-upcoming">
						<div class="dd-upcoming-stat">
							<span>Today</span><b>{{ data.kpis?.on_leave ?? 0 }}</b>
						</div>
						<div class="dd-upcoming-stat">
							<span>Next 7 days</span><b>{{ data.kpis?.on_leave_next_week ?? 0 }}</b>
						</div>
						<div class="dd-upcoming-stat">
							<span>Pending requests</span><b>{{ data.requests?.length ?? 0 }}</b>
						</div>
					</div>
				</section>
			</div>

			<section class="dd-section">
				<h2 class="dd-section-title">All statistics · {{ formatDate(data.date) }}</h2>
				<div class="dd-kpi-grid">
					<div
						v-for="kpi in kpis"
						:key="kpi.label"
						class="dd-card dd-kpi dd-kpi-clickable"
						@click="showDetail(kpi)"
					>
						<div class="dd-kpi-label">{{ kpi.label }}</div>
						<div class="dd-kpi-value" :style="{ color: kpi.color }">
							{{ kpi.value }}
						</div>
						<div class="dd-kpi-hint">{{ kpi.hint }}</div>
					</div>
				</div>
			</section>

			<section v-if="activeKpi" class="dd-section dd-detail">
				<div class="dd-heading">
					<h2 class="dd-section-title">{{ activeKpi.label }} · details</h2>
					<Button variant="ghost" @click="activeKpi = null">Close</Button>
				</div>
				<div class="dd-card dd-table-wrap">
					<table class="dd-table">
						<thead>
							<tr>
								<th>Employee</th>
								<th>Designation</th>
								<th>Department</th>
								<th>Status</th>
								<th>Details</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="row in detailRows"
								:key="row.key"
								class="dd-row"
								@click="openDetailRow(row)"
							>
								<td>
									{{ row.employee_name }}
									<span class="dd-muted">{{ row.employee }}</span>
								</td>
								<td>{{ row.designation || "—" }}</td>
								<td>{{ row.department || "—" }}</td>
								<td>{{ row.status }}</td>
								<td>{{ row.detail || "—" }}</td>
							</tr>
							<tr v-if="!detailRows.length">
								<td colspan="5" class="dd-muted">
									Nothing to show for this card.
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<section class="dd-section">
				<div class="dd-heading">
					<h2 class="dd-section-title">Pending manual attendance requests</h2>
					<span v-if="data.requests.length" class="dd-count">{{
						data.requests.length
					}}</span>
				</div>
				<div v-if="data.requests.length" class="dd-card dd-table-wrap">
					<table class="dd-table">
						<thead>
							<tr>
								<th>Employee</th>
								<th>Date</th>
								<th>Check In</th>
								<th>Check Out</th>
								<th>Reason</th>
								<th>Override</th>
								<th>Action</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="request in data.requests" :key="request.name">
								<td>
									{{ request.employee_name }}
									<span class="dd-muted">{{ request.employee }}</span>
								</td>
								<td>{{ formatDate(request.date) }}</td>
								<td>{{ request.check_in }}</td>
								<td>{{ request.check_out }}</td>
								<td>{{ request.reason }}</td>
								<td>
									<Badge
										v-if="request.override_monthly_limit"
										theme="purple"
										variant="subtle"
									>
										HR override
									</Badge>
									<span v-else class="dd-muted">—</span>
								</td>
								<td class="dd-actions">
									<Button variant="solid" @click="action(request, 'approve')"
										>Approve</Button
									>
									<Button @click="action(request, 'reject')">Reject</Button>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
				<div v-else class="dd-card dd-empty">No requests awaiting approval.</div>
			</section>

			<section class="dd-section">
				<div class="dd-heading">
					<h2 class="dd-section-title">On leave today</h2>
					<span class="dd-count">{{ data.on_leave_today.length }}</span>
				</div>
				<div v-if="data.on_leave_today.length" class="dd-card dd-table-wrap">
					<table class="dd-table">
						<thead>
							<tr>
								<th>Employee</th>
								<th>Leave type</th>
								<th>Source</th>
								<th>Request</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="leave in data.on_leave_today" :key="leave.employee">
								<td>
									{{ leave.employee_name }}
									<span class="dd-muted">{{ leave.employee }}</span>
								</td>
								<td>{{ leave.leave_type || "—" }}</td>
								<td>{{ leave.source }}</td>
								<td>
									<span
										v-if="leave.leave_application"
										class="dd-link"
										@click="
											openDoc('Leave Application', leave.leave_application)
										"
										>View request</span
									>
									<span v-else class="dd-muted">—</span>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
				<div v-else class="dd-card dd-empty">No one is on leave today.</div>
			</section>

			<section class="dd-section">
				<div class="dd-heading">
					<h2 class="dd-section-title">On leave next 7 days</h2>
					<span class="dd-count">{{ data.on_leave_next_week.length }}</span>
				</div>
				<div v-if="data.on_leave_next_week.length" class="dd-card dd-table-wrap">
					<table class="dd-table">
						<thead>
							<tr>
								<th>Employee</th>
								<th>Leave type</th>
								<th>From</th>
								<th>To</th>
								<th>Days</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="leave in data.on_leave_next_week"
								:key="leave.name"
								class="dd-row"
								@click="openDoc('Leave Application', leave.name)"
							>
								<td>
									{{ leave.employee_name }}
									<span class="dd-muted">{{ leave.employee }}</span>
								</td>
								<td>{{ leave.leave_type }}</td>
								<td>{{ formatDate(leave.from_date) }}</td>
								<td>{{ formatDate(leave.to_date) }}</td>
								<td>{{ leave.total_leave_days }}</td>
							</tr>
						</tbody>
					</table>
				</div>
				<div v-else class="dd-card dd-empty">No approved leave in the next 7 days.</div>
			</section>

			<section class="dd-section">
				<div class="dd-heading">
					<h2 class="dd-section-title">
						Shifts &amp; holidays · {{ formatDate(data.date) }}
					</h2>
					<div class="dd-chips">
						<span v-for="shift in data.shifts" :key="shift.shift" class="dd-chip">
							{{ shift.shift }} · {{ shift.count }}
						</span>
						<span class="dd-chip dd-chip-holiday"
							>{{ data.kpis.holidays }} on holiday / weekly off</span
						>
					</div>
				</div>
			</section>

			<section class="dd-section">
				<div class="dd-heading">
					<h2 class="dd-section-title">Employee-wise attendance</h2>
					<span class="dd-count">{{ filteredEmployees.length }} employees</span>
				</div>
				<div class="dd-card dd-table-wrap">
					<table class="dd-table">
						<thead>
							<tr>
								<th>Employee</th>
								<th>Designation</th>
								<th>Department</th>
								<th>Shift</th>
								<th>Status</th>
								<th>Att. In</th>
								<th>Att. Out</th>
								<th>Check-in log</th>
								<th>Check-out log</th>
								<th>Hours</th>
								<th>Flags</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="emp in filteredEmployees"
								:key="emp.name"
								class="dd-row"
								@click="openDrone(emp.name)"
							>
								<td class="dd-employee">
									<Avatar
										:image="emp.image"
										:label="emp.employee_name"
										size="sm"
									/>
									<span>
										{{ emp.employee_name }}
										<span class="dd-muted">{{ emp.name }}</span>
									</span>
								</td>
								<td>{{ emp.designation }}</td>
								<td>{{ emp.department }}</td>
								<td>{{ emp.shift || "—" }}</td>
								<td>
									<Badge variant="subtle" :theme="statusTheme(emp.status)">{{
										emp.status
									}}</Badge>
								</td>
								<td>{{ emp.in_time || "—" }}</td>
								<td>{{ emp.out_time || "—" }}</td>
								<td>{{ emp.check_in || "—" }}</td>
								<td>{{ emp.check_out || "—" }}</td>
								<td>{{ emp.working_hours || "—" }}</td>
								<td>
									<span v-if="emp.late_entry" class="dd-flag dd-flag-late"
										>Late</span
									>
									<span v-if="emp.early_exit" class="dd-flag dd-flag-early"
										>Early</span
									>
									<span v-if="emp.holiday" class="dd-flag">{{
										emp.holiday
									}}</span>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { Avatar, Badge, Button, LoadingIndicator } from "frappe-ui";

const API = "ds_hrms_changes.api.employee_dashboards";
const date = ref(new Date().toISOString().slice(0, 10));
const search = ref("");
const data = ref(null);
const loading = ref(false);
const error = ref("");

const filteredEmployees = computed(() => {
	const term = search.value.trim().toLowerCase();
	if (!term || !data.value) return data.value?.employees || [];
	return data.value.employees.filter((emp) =>
		[emp.employee_name, emp.name, emp.designation, emp.department].some((value) =>
			String(value || "")
				.toLowerCase()
				.includes(term)
		)
	);
});

const dayParts = computed(() => {
	const value = new Date(`${data.value?.date || new Date().toISOString().slice(0, 10)}T00:00:00`);
	return {
		day: value.getDate(),
		month: value.toLocaleDateString("en", { month: "short" }).toUpperCase(),
		weekday: value.toLocaleDateString("en", { weekday: "long" }),
	};
});

const dailySpotlight = computed(() => {
	const k = data.value?.kpis || {};
	const total = k.total_employees || 1;
	const rate = Math.round(((k.present || 0) / total) * 100);
	return [
		{ label: "Attendance", value: `${rate}%`, hint: "of active employees", mark: "✓", color: "#047857", tint: "#d1fae5" },
		{ label: "Present", value: k.present ?? 0, hint: `${k.half_day ?? 0} half day`, mark: "◉", color: "#0f766e", tint: "#ccfbf1" },
		{ label: "On leave", value: k.on_leave ?? 0, hint: `${k.on_leave_next_week ?? 0} next week`, mark: "✈", color: "#7c3aed", tint: "#ede9fe" },
		{ label: "Not marked", value: k.not_marked ?? 0, hint: "no attendance yet", mark: "◌", color: "#b45309", tint: "#fef3c7" },
		{ label: "Late / early", value: k.late_entries ?? 0, hint: `${k.early_exits ?? 0} early exits`, mark: "◔", color: "#be123c", tint: "#ffe4e6" },
		{ label: "Requests", value: k.pending_requests ?? 0, hint: "awaiting approval", mark: "＋", color: "#1d4ed8", tint: "#dbeafe" },
	];
});

const dailyMix = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Present", value: k.present || 0, color: "#10b981" },
		{ label: "On leave", value: k.on_leave || 0, color: "#3b82f6" },
		{ label: "Half day", value: k.half_day || 0, color: "#f59e0b" },
		{ label: "Absent", value: k.absent || 0, color: "#ef4444" },
		{ label: "Not marked", value: k.not_marked || 0, color: "#94a3b8" },
	].filter((part) => part.value > 0);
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

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{
			key: "all",
			label: "Active employees",
			value: k.total_employees ?? 0,
			hint: "on this site",
			color: "#374151",
		},
		{
			key: "present",
			label: "Present",
			value: k.present ?? 0,
			hint: "including WFH",
			color: "#0f9d58",
		},
		{
			key: "absent",
			label: "Absent",
			value: k.absent ?? 0,
			hint: "marked",
			color: "#dc2626",
		},
		{
			key: "half_day",
			label: "Half day",
			value: k.half_day ?? 0,
			hint: "marked",
			color: "#b7791f",
		},
		{
			key: "on_leave",
			label: "On leave",
			value: k.on_leave ?? 0,
			hint: "today",
			color: "#2563eb",
		},
		{
			key: "on_leave_next_week",
			label: "On leave next week",
			value: k.on_leave_next_week ?? 0,
			hint: "approved leave applications",
			color: "#60a5fa",
		},
		{
			key: "not_marked",
			label: "Not marked",
			value: k.not_marked ?? 0,
			hint: "no attendance yet",
			color: "#6b7280",
		},
		{
			key: "late",
			label: "Late entries",
			value: k.late_entries ?? 0,
			hint: "attendance flags",
			color: "#b45309",
		},
		{
			key: "early",
			label: "Early exits",
			value: k.early_exits ?? 0,
			hint: "attendance flags",
			color: "#7c3aed",
		},
		{
			key: "holidays",
			label: "Holiday / weekly off",
			value: k.holidays ?? 0,
			hint: "from holiday list",
			color: "#6b7280",
		},
		{
			key: "requests",
			label: "Pending requests",
			value: k.pending_requests ?? 0,
			hint: "need HR approval",
			color: "#1d4ed8",
		},
	];
});

const activeKpi = ref(null);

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
		return rows.map((r) =>
			employeeRow(r, r.status, `${r.check_in || "—"} / ${r.check_out || "—"}`)
		);
	if (key === "present")
		return rows
			.filter((r) => ["Present", "Work From Home"].includes(r.status))
			.map((r) => employeeRow(r, r.status, `${r.in_time || "—"} / ${r.out_time || "—"}`));
	if (key === "absent")
		return rows.filter((r) => r.status === "Absent").map((r) => employeeRow(r, "Absent", ""));
	if (key === "half_day")
		return rows
			.filter((r) => r.status === "Half Day")
			.map((r) => employeeRow(r, "Half Day", r.half_day_status || ""));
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
			detail: `${l.leave_type} · ${formatDate(l.from_date)} – ${formatDate(l.to_date)} · ${
				l.total_leave_days
			}d`,
			doctype: "Leave Application",
			name: l.name,
		}));
	if (key === "not_marked")
		return rows
			.filter((r) => r.status === "Not Marked")
			.map((r) => employeeRow(r, "Not Marked", ""));
	if (key === "late")
		return rows
			.filter((r) => r.late_entry)
			.map((r) => employeeRow(r, "Present", `In ${r.in_time || "—"}`));
	if (key === "early")
		return rows
			.filter((r) => r.early_exit)
			.map((r) => employeeRow(r, "Present", `Out ${r.out_time || "—"}`));
	if (key === "holidays")
		return rows.filter((r) => r.holiday).map((r) => employeeRow(r, r.holiday, ""));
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

function showDetail(kpi) {
	activeKpi.value = activeKpi.value?.key === kpi.key ? null : kpi;
}

function openDetailRow(row) {
	if (row.doctype && row.name) openDoc(row.doctype, row.name);
	else if (row.drone) openDrone(row.employee);
}

function formatDate(value) {
	if (!value) return "";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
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

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

function openDrone(employee) {
	window.localStorage.setItem("drone_employee", employee);
	window.frappe?.set_route("dashboard-view", "Employee Drone View");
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
	grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
.dd-mix,
.dd-mix-legend {
	display: flex;
	align-items: center;
	gap: 1rem;
}
.dd-mix-legend {
	flex: 1;
	flex-direction: column;
	align-items: stretch;
	gap: 4px;
	font-size: 11px;
}
.dd-mix-row {
	display: flex;
	align-items: center;
	gap: 6px;
}
.dd-mix-row i {
	width: 9px;
	height: 9px;
	border-radius: 2px;
}
.dd-mix-row span {
	flex: 1;
}
.dd-upcoming {
	display: flex;
	gap: 0.75rem;
	flex-wrap: wrap;
}
.dd-upcoming-stat {
	flex: 1;
	min-width: 90px;
	border-radius: 10px;
	padding: 0.75rem;
	background: var(--surface-gray-2, #f8fafc);
}
.dd-upcoming-stat span {
	display: block;
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.dd-upcoming-stat b {
	font-size: 24px;
}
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
.dd-filters {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 0.5rem;
}
.dd-label {
	font-weight: 600;
}
.dd-input {
	height: 30px;
	padding: 0 8px;
	border: 1px solid var(--outline-gray-4, #d1d5db);
	border-radius: 6px;
	background: var(--surface-modal, #fff);
	color: inherit;
}
.dd-search {
	width: 260px;
}
.dd-kpi-clickable {
	cursor: pointer;
	transition: border-color 120ms ease, box-shadow 120ms ease;
}
.dd-kpi-clickable:hover {
	border-color: var(--outline-gray-5, #9ca3af);
	box-shadow: 0 1px 4px rgb(0 0 0 / 8%);
}
.dd-detail {
	margin-top: -0.25rem;
}
.dd-state {
	padding: 3rem;
	text-align: center;
}
.dd-error {
	color: #b91c1c;
}
.dd-section {
	margin-bottom: 1.25rem;
}
.dd-heading {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-wrap: wrap;
	gap: 0.5rem;
	margin-bottom: 0.5rem;
}
.dd-section-title {
	font-size: 15px;
	font-weight: 700;
	margin: 0;
}
.dd-count {
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.dd-card {
	background: var(--surface-modal, #fff);
	border: 1px solid var(--outline-gray-3, #e5e7eb);
	border-radius: 10px;
	padding: 0.85rem;
}
.dd-kpi-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
	gap: 0.75rem;
}
.dd-kpi-label {
	color: var(--ink-gray-6, #6b7280);
}
.dd-kpi-value {
	font-size: 24px;
	font-weight: 700;
	margin: 4px 0;
}
.dd-kpi-hint {
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.dd-chips {
	display: flex;
	flex-wrap: wrap;
	gap: 0.5rem;
}
.dd-chip {
	padding: 3px 8px;
	border-radius: 999px;
	background: var(--surface-gray-2, #f3f4f6);
	font-size: 11px;
}
.dd-chip-holiday {
	background: #e5e7eb;
}
.dd-table-wrap {
	overflow-x: auto;
	padding: 0;
}
.dd-table {
	width: 100%;
	border-collapse: collapse;
	font-size: 12px;
}
.dd-table th,
.dd-table td {
	padding: 8px 10px;
	text-align: left;
	white-space: nowrap;
	border-bottom: 1px solid var(--outline-gray-3, #e5e7eb);
}
.dd-table th {
	position: sticky;
	top: 0;
	background: var(--surface-gray-2, #f9fafb);
	font-weight: 600;
	z-index: 1;
}
.dd-row {
	cursor: pointer;
}
.dd-row:hover {
	background: var(--surface-gray-2, #f9fafb);
}
.dd-employee {
	display: flex;
	align-items: center;
	gap: 0.5rem;
}
.dd-muted {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
}
.dd-link {
	color: #2563eb;
	cursor: pointer;
	text-decoration: underline;
}
.dd-actions {
	display: flex;
	gap: 0.5rem;
}
.dd-flag {
	display: inline-block;
	margin-right: 4px;
	padding: 2px 6px;
	border-radius: 999px;
	background: #f3f4f6;
	font-size: 10px;
}
.dd-flag-late {
	background: #fef3c7;
	color: #92400e;
}
.dd-flag-early {
	background: #ede9fe;
	color: #6d28d9;
}
.dd-empty {
	color: var(--ink-gray-6, #6b7280);
}
</style>
