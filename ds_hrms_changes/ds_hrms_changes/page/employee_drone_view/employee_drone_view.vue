<template>
	<div class="drv">
		<header class="drv-header">
			<div>
				<h1 class="drv-title">Employee Drone View</h1>
				<p class="drv-subtitle">
					A calendar-year view of attendance, leaves and check-in KPIs
				</p>
			</div>
			<div class="drv-filters">
				<label class="drv-label" for="drv-employee">Employee</label>
				<Select
					id="drv-employee"
					:options="employeeOptions"
					v-model="selectedEmployee"
					placeholder="Select an employee"
					class="drv-select"
				/>
				<label class="drv-label" for="drv-year">Year</label>
				<Select
					id="drv-year"
					:options="yearOptions"
					v-model="selectedYear"
					class="drv-year"
				/>
				<label class="drv-label" for="drv-month">Month</label>
				<Select
					id="drv-month"
					:options="monthOptions"
					v-model="selectedMonth"
					class="drv-month-select"
				/>
				<Button @click="load" :loading="loading">Refresh</Button>
			</div>
		</header>

		<div v-if="loading && !data" class="drv-state"><LoadingIndicator /></div>
		<div v-else-if="error" class="drv-state drv-error">{{ error }}</div>

		<template v-else-if="data">
			<div class="drv-pair">
			<section class="drv-card drv-profile">
				<Avatar
					:image="data.profile.image"
					:label="data.profile.employee_name"
					size="xl"
					shape="circle"
				/>
				<div class="drv-profile-main">
					<div class="drv-profile-name">
						{{ data.profile.employee_name }}
						<Badge
							:variant="'subtle'"
							:theme="data.profile.status === 'Active' ? 'green' : 'gray'"
						>
							{{ data.profile.status }}
						</Badge>
					</div>
					<div class="drv-profile-meta">
						{{ data.profile.designation || "—" }}
						<span v-if="data.profile.department">
							· {{ data.profile.department }}</span
						>
						<span> · {{ data.profile.name }}</span>
					</div>
					<div class="drv-profile-meta">
						<span v-if="data.profile.reports_to"
							>Reports to: {{ data.profile.reports_to }}</span
						>
						<span v-if="data.profile.date_of_joining">
							&nbsp;· Joined {{ formatDate(data.profile.date_of_joining) }}
						</span>
						<span v-if="data.profile.company"> · {{ data.profile.company }}</span>
					</div>
				</div>
				<Button variant="outline" @click="openDoc('Employee', data.profile.name)">
					Open Employee
				</Button>
			</section>

			<section class="drv-section">
				<h2 class="drv-section-title">Leave balance</h2>
				<div v-if="data.leaves.length" class="drv-leave-grid">
					<div
						v-for="leave in data.leaves"
						:key="leave.leave_type"
						class="drv-card drv-leave"
					>
						<div class="drv-leave-top">
							<span class="drv-leave-name">{{ leave.leave_type }}</span>
							<span class="drv-leave-balance">{{ leave.balance }}</span>
						</div>
						<div class="drv-leave-caption">days remaining</div>
						<Progress :value="leavePercent(leave)" />
						<div class="drv-leave-foot">
							Allocated {{ leave.allocated }} · Taken {{ leave.taken }}
						</div>
					</div>
				</div>
				<div v-else class="drv-empty">No leave allocation found.</div>
			</section>
			</div>

			<div class="drv-pair">
			<section class="drv-section">
				<div class="drv-calendar-head">
					<h2 class="drv-section-title">Manual Attendance CheckIn Requests</h2>
					<Button variant="solid" @click="newManualRequest">New Request</Button>
				</div>
				<div class="drv-card drv-manual">
					<div class="drv-manual-top">
						<div>
							<div class="drv-manual-value">
								{{ data.manual_requests?.remaining ?? 0 }}
								<span class="drv-manual-limit"
									>/ {{ data.manual_requests?.limit ?? 0 }}</span
								>
							</div>
							<div class="drv-leave-caption">
								requests left this month ·
								{{ data.manual_requests?.used ?? 0 }} used
							</div>
						</div>
						<Progress :value="manualUsedPercent" />
					</div>
					<div v-if="data.manual_requests?.recent?.length" class="drv-manual-list">
						<div
							v-for="request in data.manual_requests.recent"
							:key="request.name"
							class="drv-manual-item"
							@click="openDoc('Manual Attendance CheckIn Request', request.name)"
						>
							<span>{{ formatDate(request.date) }}</span>
							<span>{{ request.check_in }} – {{ request.check_out }}</span>
							<Badge theme="blue" variant="subtle">{{ request.status }}</Badge>
							<span
								v-if="request.override_monthly_limit"
								class="drv-manual-override"
							>
								HR override
							</span>
						</div>
					</div>
					<div v-else class="drv-empty">No manual requests this month.</div>
				</div>
			</section>

			<section class="drv-section">
				<div class="drv-calendar-head">
					<h2 class="drv-section-title">Overtime · this month</h2>
				</div>
				<div class="drv-card drv-overtime">
					<div class="drv-overtime-top">
						<div>
							<div class="drv-overtime-value">
								{{ data.overtime?.overall_score ?? 0 }}
							</div>
							<div class="drv-leave-caption">
								overall score · {{ data.overtime?.total_hours ?? 0 }} overtime
								hours
							</div>
						</div>
						<div class="drv-overtime-breakdown">
							<span
								>Justified: <b>{{ data.overtime?.justified_hours ?? 0 }}h</b></span
							>
							<span
								>Partially:
								<b>{{ data.overtime?.partially_justified_hours ?? 0 }}h</b></span
							>
							<span
								>Not justified:
								<b>{{ data.overtime?.not_justified_hours ?? 0 }}h</b></span
							>
						</div>
					</div>
				</div>
			</section>
			</div>

			<section class="drv-section">
				<h2 class="drv-section-title">
					{{ data.year }} at a glance · {{ monthLabel }}
				</h2>
				<div class="drv-kpi-grid">
					<div v-for="kpi in kpis" :key="kpi.label" class="drv-card drv-kpi">
						<div class="drv-kpi-label">{{ kpi.label }}</div>
						<div class="drv-kpi-value" :style="{ color: kpi.color }">
							{{ kpi.value }}
						</div>
						<div class="drv-kpi-hint">{{ kpi.hint }}</div>
					</div>
				</div>
			</section>

			<section class="drv-section">
				<div class="drv-calendar-head">
					<h2 class="drv-section-title">
						Attendance calendar · {{ data.year }} · {{ monthLabel }}
					</h2>
					<div class="drv-legend">
						<span v-for="item in legend" :key="item.label" class="drv-legend-item">
							<i :class="['drv-swatch', item.class]"></i>{{ item.label }}
						</span>
					</div>
				</div>
				<div class="drv-months">
					<div
						v-for="month in months"
						:key="month.label"
						class="drv-card drv-month"
						:class="{ 'drv-month-active': month.active }"
					>
						<h3 class="drv-month-name">{{ month.label }}</h3>
						<div class="drv-weekdays">
							<span v-for="day in weekdays" :key="day">{{ day }}</span>
						</div>
						<div class="drv-grid">
							<div
								v-for="(cell, index) in month.cells"
								:key="index"
								:class="['drv-day', cell.class, { 'drv-clickable': cell.name }]"
								:title="cell.title"
								@click="openCell(cell)"
							>
								<span v-if="cell.day">{{ cell.day }}</span>
								<span v-if="cell.late" class="drv-dot drv-dot-late"></span>
								<span v-if="cell.early" class="drv-dot drv-dot-early"></span>
							</div>
						</div>
					</div>
				</div>
			</section>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { Avatar, Badge, Button, LoadingIndicator, Progress, Select } from "frappe-ui";

const API = "ds_hrms_changes.api.employee_drone_view";

const employees = ref([]);
const years = ref([]);
const selectedEmployee = ref(null);
const selectedYear = ref(String(new Date().getFullYear()));
const selectedMonth = ref("0");
const data = ref(null);
const loading = ref(false);
const error = ref("");

const employeeOptions = computed(() =>
	employees.value.map((e) => ({
		label: `${e.employee_name} (${e.name})`,
		value: e.name,
	}))
);
const yearOptions = computed(() => years.value.map((y) => String(y)));
const monthOptions = [
	{ label: "All months", value: "0" },
	...Array.from({ length: 12 }, (_, i) => ({
		label: new Date(2000, i, 1).toLocaleDateString("en", { month: "long" }),
		value: String(i + 1),
	})),
];
const monthLabel = computed(() =>
	Number(selectedMonth.value)
		? monthOptions[Number(selectedMonth.value)].label
		: "Full year"
);

const weekdays = ["M", "T", "W", "T", "F", "S", "S"];

function statusClass(status) {
	return `drv-status-${String(status || "none")
		.toLowerCase()
		.replace(/\s+/g, "-")}`;
}

const legend = [
	{ label: "Present", class: statusClass("Present") },
	{ label: "Half Day", class: statusClass("Half Day") },
	{ label: "On Leave", class: statusClass("On Leave") },
	{ label: "Absent", class: statusClass("Absent") },
	{ label: "Holiday", class: statusClass("Holiday") },
	{ label: "Weekly Off", class: statusClass("Weekly Off") },
];

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Present days", value: k.present ?? 0, hint: "including WFH", color: "#0f9d58" },
		{
			label: "Half days",
			value: k.half_day ?? 0,
			hint: "marked for the year",
			color: "#b7791f",
		},
		{
			label: "Absent days",
			value: k.absent ?? 0,
			hint: "marked for the year",
			color: "#dc2626",
		},
		{
			label: "On leave",
			value: k.on_leave ?? 0,
			hint: "marked for the year",
			color: "#2563eb",
		},
		{
			label: "Late entries",
			value: k.late_entries ?? 0,
			hint: "from attendance flags",
			color: "#b45309",
		},
		{
			label: "Early exits",
			value: k.early_exits ?? 0,
			hint: "from attendance flags",
			color: "#7c3aed",
		},
		{
			label: "Avg in time",
			value: k.avg_in_time || "—",
			hint: "check-in average",
			color: "#374151",
		},
		{
			label: "Avg out time",
			value: k.avg_out_time || "—",
			hint: "check-out average",
			color: "#374151",
		},
		{
			label: "Total hours",
			value: k.total_hours ?? 0,
			hint: "logged this year",
			color: "#0f766e",
		},
		{
			label: "Attendance %",
			value: `${k.attendance_rate ?? 0}%`,
			hint: "days worked / working days",
			color: "#1d4ed8",
		},
		{
			label: "Manual requests left",
			value: data.value?.manual_requests?.remaining ?? 0,
			hint: `of ${data.value?.manual_requests?.limit ?? 0} this month`,
			color: "#b45309",
		},
		{
			label: "Overtime score",
			value: data.value?.overtime?.overall_score ?? 0,
			hint: `${data.value?.overtime?.total_hours ?? 0} hours this month`,
			color: "#0f766e",
		},
	];
});

const manualUsedPercent = computed(() => {
	const q = data.value?.manual_requests;
	if (!q?.limit) return 0;
	return Math.min(100, Math.round((q.used / q.limit) * 100));
});

const months = computed(() => {
	if (!data.value) return [];
	const year = Number(selectedYear.value);
	const lang = window.frappe?.boot?.lang || "en";
	return Array.from({ length: 12 }, (_, monthIndex) => {
		const first = new Date(year, monthIndex, 1);
		const offset = (first.getDay() + 6) % 7;
		const total = new Date(year, monthIndex + 1, 0).getDate();
		const cells = [];
		for (let i = 0; i < offset; i++) cells.push({ empty: true, class: "drv-empty-day" });
		for (let day = 1; day <= total; day++) {
			const key = `${year}-${String(monthIndex + 1).padStart(2, "0")}-${String(day).padStart(
				2,
				"0"
			)}`;
			const event = data.value.events[key];
			cells.push({
				day,
				key,
				class: statusClass(event?.status || "none"),
				title: dayTitle(key, event),
				late: Boolean(event?.late),
				early: Boolean(event?.early),
				name: event?.name,
				doctype: event?.doctype,
			});
		}
		return {
			label: first.toLocaleDateString(lang, { month: "short" }),
			month: monthIndex + 1,
			active: !Number(selectedMonth.value) || Number(selectedMonth.value) === monthIndex + 1,
			cells,
		};
	});
});

function formatDate(value) {
	if (!value) return "";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function dayTitle(key, event) {
	const date = new Date(`${key}T00:00:00`).toLocaleDateString("en", {
		day: "numeric",
		month: "short",
		year: "numeric",
	});
	if (!event) return date;
	const parts = [date, event.status];
	if (event.leave_type) parts.push(event.leave_type);
	if (event.in_time) parts.push(`In ${event.in_time}`);
	if (event.out_time) parts.push(`Out ${event.out_time}`);
	if (event.hours) parts.push(`${event.hours}h`);
	if (event.late) parts.push("Late entry");
	if (event.early) parts.push("Early exit");
	return parts.join(" · ");
}

function leavePercent(leave) {
	if (!leave.allocated) return 0;
	return Math.min(100, Math.round((leave.taken / leave.allocated) * 100));
}

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

function openCell(cell) {
	if (cell.name && cell.doctype) openDoc(cell.doctype, cell.name);
}

function newManualRequest() {
	if (!data.value?.profile?.name) return;
	window.frappe?.new_doc("Manual Attendance CheckIn Request", {
		employee: data.value.profile.name,
	});
}

async function load() {
	if (!selectedEmployee.value || !selectedYear.value) return;
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_drone_view`, {
			employee: selectedEmployee.value,
			year: Number(selectedYear.value),
			month: Number(selectedMonth.value),
		});
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
}

onMounted(async () => {
	try {
		const [options, yearList] = await Promise.all([
			window.frappe.xcall(`${API}.get_employee_options`),
			window.frappe.xcall(`${API}.get_years`),
		]);
		employees.value = options || [];
		years.value = yearList || [];
		const fromOtherDashboard = window.localStorage.getItem("drone_employee");
		const own = employees.value.find(
			(e) => e.name === fromOtherDashboard || e.user_id === window.frappe.session.user
		);
		selectedEmployee.value = own?.name || employees.value[0]?.name || null;
		window.localStorage.removeItem("drone_employee");
		if (!years.value.includes(Number(selectedYear.value))) {
			selectedYear.value = years.value[0] || selectedYear.value;
		}
		await load();
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
	}
});

watch([selectedEmployee, selectedYear, selectedMonth], load);
</script>

<style scoped>
.drv {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	padding: 1.25rem;
	color: var(--ink-gray-8, #1f2937);
	font-size: 13px;
}
.drv-header {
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
.drv-title {
	font-size: 20px;
	font-weight: 700;
	margin: 0;
}
.drv-subtitle {
	margin: 4px 0 0;
	color: var(--ink-gray-6, #6b7280);
}
.drv-filters {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 0.5rem;
}
.drv-label {
	font-weight: 600;
	color: var(--ink-gray-7, #374151);
}
.drv-select {
	width: 230px;
}
.drv-year {
	width: 90px;
}
.drv-state {
	padding: 3rem;
	text-align: center;
}
.drv-error {
	color: #b91c1c;
}
.drv-card {
	background: var(--surface-modal, #fff);
	border: 1px solid var(--outline-gray-3, #e5e7eb);
	border-radius: 10px;
	padding: 1rem;
}
.drv-profile {
	display: flex;
	align-items: center;
	gap: 1rem;
	margin-bottom: 1.25rem;
}
.drv-profile-main {
	flex: 1;
}
.drv-profile-name {
	font-size: 16px;
	font-weight: 700;
	display: flex;
	align-items: center;
	gap: 0.5rem;
}
.drv-profile-meta {
	color: var(--ink-gray-6, #6b7280);
	margin-top: 2px;
}
.drv-pair {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
	gap: 0.75rem;
	align-items: start;
	margin-bottom: 1.25rem;
}
.drv-pair .drv-section,
.drv-pair .drv-profile {
	margin-bottom: 0;
}
.drv-section {
	margin-bottom: 1.25rem;
}
.drv-section-title {
	font-size: 15px;
	font-weight: 700;
	margin: 0 0 0.75rem;
}
.drv-leave-grid,
.drv-kpi-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
	gap: 0.75rem;
}
.drv-leave-top {
	display: flex;
	justify-content: space-between;
	align-items: baseline;
}
.drv-leave-name {
	font-weight: 600;
}
.drv-leave-balance {
	font-size: 22px;
	font-weight: 700;
	color: #1d4ed8;
}
.drv-leave-caption,
.drv-leave-foot {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
	margin: 2px 0 6px;
}
.drv-kpi-label {
	color: var(--ink-gray-6, #6b7280);
}
.drv-kpi-value {
	font-size: 24px;
	font-weight: 700;
	margin: 4px 0;
}
.drv-kpi-hint {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
}
.drv-manual-top {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 1rem;
}
.drv-manual-top > :last-child {
	width: 45%;
	max-width: 240px;
}
.drv-manual-value {
	font-size: 24px;
	font-weight: 700;
	color: #b45309;
}
.drv-manual-limit {
	font-size: 14px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-manual-list {
	margin-top: 0.75rem;
	border-top: 1px solid var(--outline-gray-3, #e5e7eb);
}
.drv-manual-item {
	display: flex;
	align-items: center;
	gap: 0.75rem;
	padding: 0.4rem 0;
	border-bottom: 1px solid var(--outline-gray-3, #e5e7eb);
	cursor: pointer;
}
.drv-manual-item:hover {
	background: var(--surface-gray-2, #f9fafb);
}
.drv-manual-override {
	margin-left: auto;
	font-size: 10px;
	color: #7c3aed;
}
.drv-overtime-top {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-wrap: wrap;
	gap: 1rem;
}
.drv-overtime-value {
	font-size: 24px;
	font-weight: 700;
	color: #0f766e;
}
.drv-overtime-breakdown {
	display: flex;
	flex-wrap: wrap;
	gap: 1rem;
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
}
.drv-empty {
	color: var(--ink-gray-6, #6b7280);
}
.drv-calendar-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-wrap: wrap;
	gap: 0.5rem;
}
.drv-legend {
	display: flex;
	flex-wrap: wrap;
	gap: 0.75rem;
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-legend-item {
	display: inline-flex;
	align-items: center;
	gap: 4px;
}
.drv-swatch {
	width: 11px;
	height: 11px;
	border-radius: 3px;
	display: inline-block;
}
.drv-month-select {
	width: 120px;
}
.drv-months {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
	gap: 0.75rem;
}
.drv-month {
	padding: 0.75rem;
	transition: border-color 120ms ease, box-shadow 120ms ease, opacity 120ms ease;
}
.drv-month:not(.drv-month-active) {
	opacity: 0.55;
}
.drv-month-active {
	border-color: var(--outline-gray-6, #6b7280);
	box-shadow: 0 0 0 2px rgb(59 130 246 / 18%);
}
.drv-month-name {
	font-size: 13px;
	font-weight: 700;
	margin: 0 0 0.5rem;
}
.drv-weekdays,
.drv-grid {
	display: grid;
	grid-template-columns: repeat(7, 1fr);
	gap: 2px;
}
.drv-weekdays {
	color: var(--ink-gray-6, #6b7280);
	font-size: 10px;
	text-align: center;
	margin-bottom: 3px;
}
.drv-day {
	position: relative;
	aspect-ratio: 1;
	border-radius: 4px;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 10px;
	font-weight: 600;
}
.drv-clickable {
	cursor: pointer;
}
.drv-clickable:hover {
	outline: 1px solid var(--outline-gray-5, #9ca3af);
}
.drv-empty-day {
	visibility: hidden;
}
.drv-dot {
	position: absolute;
	bottom: 2px;
	width: 4px;
	height: 4px;
	border-radius: 50%;
}
.drv-dot-late {
	background: #b45309;
}
.drv-dot-early {
	background: #7c3aed;
	left: 4px;
}
.drv-status-present {
	background: #d1fae5;
	color: #065f46;
}
.drv-status-work-from-home {
	background: #a7f3d0;
	color: #065f46;
}
.drv-status-half-day {
	background: #fef3c7;
	color: #92400e;
}
.drv-status-on-leave {
	background: #bfdbfe;
	color: #1e40af;
}
.drv-status-absent {
	background: #fecaca;
	color: #991b1b;
}
.drv-status-holiday {
	background: #e5e7eb;
	color: #4b5563;
}
.drv-status-weekly-off {
	background: #f3f4f6;
	color: #9ca3af;
}
.drv-status-none {
	background: var(--surface-gray-2, #f9fafb);
	color: var(--ink-gray-7, #374151);
}
</style>
