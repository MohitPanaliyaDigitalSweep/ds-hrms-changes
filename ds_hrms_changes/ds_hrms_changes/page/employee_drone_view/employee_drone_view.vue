<template>
	<div class="drv">
		<header class="drv-header">
			<div>
				<h1 class="drv-title">Employee Drone View</h1>
				<p class="drv-subtitle">
					A complete picture of attendance, leave and work patterns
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
			<!-- Hero profile -->
			<section class="drv-hero">
				<div class="drv-hero-art" aria-hidden="true"></div>
				<div class="drv-hero-avatar-wrap">
					<Avatar
						:image="data.profile.image"
						:label="data.profile.employee_name"
						size="3xl"
						theme="gray"
						class="drv-hero-avatar"
					/>
					<span
						class="drv-hero-online"
						:class="data.profile.status === 'Active' ? 'is-active' : ''"
						:title="data.profile.status"
					></span>
				</div>
				<div class="drv-hero-info">
					<div class="drv-hero-eyebrow">EMPLOYEE SNAPSHOT</div>
					<div class="drv-hero-name-row">
						<h2 class="drv-hero-name">{{ data.profile.employee_name }}</h2>
						<Badge
							variant="subtle"
							:theme="data.profile.status === 'Active' ? 'green' : 'gray'"
						>
							{{ data.profile.status }}
						</Badge>
					</div>
					<div class="drv-hero-role">
						{{ data.profile.designation || "—" }}
						<span v-if="data.profile.department">· {{ data.profile.department }}</span>
					</div>
					<div class="drv-hero-chips">
						<span class="drv-chip">{{ data.profile.name }}</span>
						<span v-if="data.profile.company" class="drv-chip">
							{{ data.profile.company }}
						</span>
						<span v-if="data.profile.branch" class="drv-chip">
							{{ data.profile.branch }}
						</span>
						<span v-if="data.profile.date_of_joining" class="drv-chip">
							Joined {{ formatDate(data.profile.date_of_joining) }}
						</span>
						<span v-if="tenure" class="drv-chip drv-chip-accent">{{ tenure }}</span>
						<span v-if="data.profile.reports_to" class="drv-chip">
							Reports to {{ data.profile.reports_to }}
						</span>
					</div>
				</div>
				<div class="drv-hero-actions">
					<Button variant="outline" @click="openDoc('Employee', data.profile.name)">
						Open Employee
					</Button>
				</div>
			</section>

			<!-- Headline statistics -->
			<section class="drv-spotlight">
				<div v-for="stat in spotlight" :key="stat.label" class="drv-spot">
					<div class="drv-spot-top">
						<span class="drv-spot-icon" :style="{ background: stat.tint, color: stat.color }">
							{{ stat.mark }}
						</span>
						<span class="drv-spot-label">{{ stat.label }}</span>
					</div>
					<div class="drv-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="drv-spot-hint">{{ stat.hint }}</div>
				</div>
			</section>

			<!-- Visual analytics -->
			<div class="drv-visual-grid">
				<section class="drv-card drv-panel">
					<h3 class="drv-panel-title">Attendance mix · {{ monthLabel }}</h3>
					<div class="drv-mix">
						<div class="drv-donut" :style="{ background: donutStyle }">
							<div class="drv-donut-hole">
								<b>{{ mixTotal }}</b><span>days</span>
							</div>
						</div>
						<div class="drv-mix-legend">
							<div v-for="part in attendanceMix" :key="part.label" class="drv-mix-row">
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span>
								<b>{{ part.value }}</b>
							</div>
						</div>
					</div>
				</section>

				<section class="drv-card drv-panel">
					<h3 class="drv-panel-title">Monthly activity · {{ data.year }}</h3>
					<div class="drv-trend">
						<div v-for="m in trend" :key="m.label" class="drv-trend-col" :title="m.title">
							<div class="drv-trend-bars">
								<i class="drv-bar-present" :style="{ height: m.present + '%' }"></i>
								<i class="drv-bar-leave" :style="{ height: m.leave + '%' }"></i>
								<i class="drv-bar-absent" :style="{ height: m.absent + '%' }"></i>
							</div>
							<span>{{ m.label }}</span>
						</div>
					</div>
					<div class="drv-trend-legend">
						<span><i class="drv-bar-present"></i>Present</span>
						<span><i class="drv-bar-leave"></i>On leave</span>
						<span><i class="drv-bar-absent"></i>Absent</span>
					</div>
				</section>

				<section class="drv-card drv-panel">
					<h3 class="drv-panel-title">Leave balance</h3>
					<div v-if="data.leaves.length" class="drv-leaves">
						<div v-for="leave in data.leaves" :key="leave.leave_type" class="drv-leave">
							<div class="drv-leave-top">
								<span class="drv-leave-name">{{ leave.leave_type }}</span>
								<span class="drv-leave-balance">{{ leave.balance }}</span>
							</div>
							<div class="drv-leave-caption">
								days left · {{ leave.taken }}/{{ leave.allocated }} used
							</div>
							<div class="drv-leave-track">
								<i :style="{ width: leavePercent(leave) + '%' }"></i>
							</div>
						</div>
					</div>
					<div v-else class="drv-empty">No leave allocation found.</div>
				</section>
			</div>

			<!-- Requests and overtime -->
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
									overall score · {{ data.overtime?.total_minutes ?? 0 }} overtime
									minutes
								</div>
							</div>
							<div class="drv-overtime-breakdown">
								<span>Justified: <b>{{ data.overtime?.justified_minutes ?? 0 }}m</b></span>
								<span>
									Partially:
									<b>{{ data.overtime?.partially_justified_minutes ?? 0 }}m</b>
								</span>
								<span>
									Not justified:
									<b>{{ data.overtime?.not_justified_minutes ?? 0 }}m</b>
								</span>
							</div>
						</div>
					</div>
				</section>
			</div>

			<!-- All statistics -->
			<section class="drv-section">
				<h2 class="drv-section-title">
					All statistics · {{ data.year }} · {{ monthLabel }}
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

			<!-- Calendar -->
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

const mixColors = {
	Present: "#10b981",
	"Work From Home": "#14b8a6",
	"Half Day": "#f59e0b",
	"On Leave": "#3b82f6",
	Absent: "#ef4444",
	Holiday: "#cbd5e1",
	"Weekly Off": "#94a3b8",
};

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

const tenure = computed(() => {
	const joined = data.value?.profile?.date_of_joining;
	if (!joined) return "";
	const start = new Date(String(joined).slice(0, 10));
	if (Number.isNaN(start.getTime())) return "";
	let months =
		(new Date().getFullYear() - start.getFullYear()) * 12 +
		(new Date().getMonth() - start.getMonth());
	if (months < 1) return "< 1 month";
	const years = Math.floor(months / 12);
	months -= years * 12;
	return [years && `${years}y`, months && `${months}m`].filter(Boolean).join(" ");
});

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Present days", value: k.present ?? 0, hint: "including WFH", color: "#0f9d58" },
		{
			label: "Half days",
			value: k.half_day ?? 0,
			hint: "marked for the period",
			color: "#b7791f",
		},
		{
			label: "Absent days",
			value: k.absent ?? 0,
			hint: "marked for the period",
			color: "#dc2626",
		},
		{
			label: "On leave",
			value: k.on_leave ?? 0,
			hint: "marked for the period",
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
			hint: "logged this period",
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
			hint: `${data.value?.overtime?.total_minutes ?? 0} minutes this month`,
			color: "#0f766e",
		},
	];
});

const spotlight = computed(() => {
	const k = data.value?.kpis || {};
	const leaves = data.value?.leaves || [];
	return [
		{
			label: "Attendance",
			value: `${k.attendance_rate ?? 0}%`,
			hint: "of working days",
			mark: "✓",
			color: "#047857",
			tint: "#d1fae5",
		},
		{
			label: "Present days",
			value: k.present ?? 0,
			hint: `${k.half_day ?? 0} half · ${k.absent ?? 0} absent`,
			mark: "◉",
			color: "#0f766e",
			tint: "#ccfbf1",
		},
		{
			label: "Hours logged",
			value: k.total_hours ?? 0,
			hint: `avg ${k.avg_hours ?? 0}h / worked day`,
			mark: "◷",
			color: "#1d4ed8",
			tint: "#dbeafe",
		},
		{
			label: "Leave balance",
			value: leaves.reduce((sum, l) => sum + (l.balance || 0), 0),
			hint: `${leaves.length} leave types`,
			mark: "✈",
			color: "#7c3aed",
			tint: "#ede9fe",
		},
		{
			label: "Punctuality",
			value: k.late_entries ?? 0,
			hint: `${k.early_exits ?? 0} early exits`,
			mark: "◔",
			color: "#b45309",
			tint: "#fef3c7",
		},
		{
			label: "Overtime",
			value: data.value?.overtime?.overall_score ?? 0,
			hint: `${data.value?.overtime?.total_minutes ?? 0} minutes`,
			mark: "＋",
			color: "#be123c",
			tint: "#ffe4e6",
		},
	];
});

const attendanceMix = computed(() => {
	const counts = {};
	Object.values(data.value?.month_events || {}).forEach((event) => {
		counts[event.status] = (counts[event.status] || 0) + 1;
	});
	return Object.entries(counts)
		.sort((a, b) => b[1] - a[1])
		.map(([label, value]) => ({ label, value, color: mixColors[label] || "#cbd5e1" }));
});
const mixTotal = computed(() =>
	attendanceMix.value.reduce((sum, part) => sum + part.value, 0)
);
const donutStyle = computed(() => {
	const total = mixTotal.value || 1;
	let start = 0;
	const parts = attendanceMix.value.map((part) => {
		const end = start + (part.value / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const trend = computed(() => {
	const buckets = Array.from({ length: 12 }, (_, i) => ({
		label: new Date(2000, i, 1).toLocaleDateString("en", { month: "short" }),
		present: 0,
		leave: 0,
		absent: 0,
	}));
	Object.entries(data.value?.events || {}).forEach(([date, event]) => {
		const index = Number(date.slice(5, 7)) - 1;
		if (!buckets[index]) return;
		if (event.status === "Present" || event.status === "Work From Home")
			buckets[index].present++;
		else if (event.status === "On Leave") buckets[index].leave++;
		else if (event.status === "Absent") buckets[index].absent++;
	});
	const max = Math.max(1, ...buckets.flatMap((b) => [b.present, b.leave, b.absent]));
	return buckets.map((bucket) => ({
		...bucket,
		present: (bucket.present / max) * 100,
		leave: (bucket.leave / max) * 100,
		absent: (bucket.absent / max) * 100,
		title: `Present ${Math.round(bucket.present)}% · Leave ${Math.round(
			bucket.leave
		)}% · Absent ${Math.round(bucket.absent)}%`,
	}));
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
	font-size: 12px;
	font-weight: 600;
}
.drv-select {
	width: 230px;
}
.drv-year {
	width: 90px;
}
.drv-month-select {
	width: 130px;
}
.drv-state {
	padding: 3rem;
	text-align: center;
}
.drv-error {
	color: #b91c1c;
}

/* Hero */
.drv-hero {
	position: relative;
	display: flex;
	align-items: center;
	gap: 1.5rem;
	overflow: hidden;
	border-radius: 16px;
	padding: 1.5rem 1.75rem;
	margin-bottom: 1rem;
	color: #fff;
	background: linear-gradient(120deg, #0f766e 0%, #0ea5e9 52%, #4f46e5 100%);
	box-shadow: 0 12px 30px rgb(15 118 110 / 18%);
}
.drv-hero-art {
	position: absolute;
	inset: 0;
	pointer-events: none;
	background:
		radial-gradient(circle at 88% 20%, rgb(255 255 255 / 22%) 0 90px, transparent 92px),
		radial-gradient(circle at 70% 120%, rgb(255 255 255 / 12%) 0 160px, transparent 162px);
}
.drv-hero-avatar-wrap {
	position: relative;
	flex: 0 0 auto;
}
.drv-hero-avatar {
	width: 112px !important;
	height: 112px !important;
	border: 4px solid rgb(255 255 255 / 85%);
	box-shadow: 0 10px 24px rgb(2 6 23 / 28%);
}
.drv-hero-online {
	position: absolute;
	right: 4px;
	bottom: 6px;
	width: 16px;
	height: 16px;
	border: 3px solid #fff;
	border-radius: 50%;
	background: #cbd5e1;
}
.drv-hero-online.is-active {
	background: #22c55e;
}
.drv-hero-info {
	position: relative;
	flex: 1;
	min-width: 0;
}
.drv-hero-eyebrow {
	font-size: 10px;
	font-weight: 700;
	letter-spacing: 0.16em;
	opacity: 0.8;
}
.drv-hero-name-row {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 0.5rem;
	margin-top: 2px;
}
.drv-hero-name {
	margin: 0;
	font-size: 26px;
	font-weight: 700;
	line-height: 1.2;
}
.drv-hero-role {
	margin-top: 2px;
	font-size: 13px;
	opacity: 0.9;
}
.drv-hero-chips {
	display: flex;
	flex-wrap: wrap;
	gap: 0.4rem;
	margin-top: 0.75rem;
}
.drv-chip {
	border: 1px solid rgb(255 255 255 / 28%);
	border-radius: 999px;
	padding: 2px 9px;
	font-size: 11px;
	background: rgb(255 255 255 / 12%);
}
.drv-chip-accent {
	background: rgb(255 255 255 / 25%);
	font-weight: 700;
}
.drv-hero-actions {
	position: relative;
	flex: 0 0 auto;
}
.drv-hero-actions :deep(.btn) {
	border-color: rgb(255 255 255 / 70%);
	color: #fff;
	background: rgb(255 255 255 / 10%);
}

/* Spotlight stats */
.drv-spotlight {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
.drv-spot {
	border: 1px solid var(--outline-gray-3, #e5e7eb);
	border-radius: 12px;
	padding: 0.85rem 1rem;
	background: var(--surface-modal, #fff);
	box-shadow: 0 2px 8px rgb(15 23 42 / 4%);
}
.drv-spot-top {
	display: flex;
	align-items: center;
	gap: 0.5rem;
}
.drv-spot-icon {
	display: grid;
	place-items: center;
	width: 26px;
	height: 26px;
	border-radius: 8px;
	font-size: 14px;
	font-weight: 700;
}
.drv-spot-label {
	font-size: 11px;
	font-weight: 600;
	color: var(--ink-gray-6, #6b7280);
}
.drv-spot-value {
	margin-top: 0.35rem;
	font-size: 26px;
	font-weight: 700;
	line-height: 1;
}
.drv-spot-hint {
	margin-top: 0.25rem;
	font-size: 10px;
	color: var(--ink-gray-6, #6b7280);
}

/* Visual grid */
.drv-visual-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
.drv-card {
	background: var(--surface-modal, #fff);
	border: 1px solid var(--outline-gray-3, #e5e7eb);
	border-radius: 10px;
	padding: 1rem;
}
.drv-panel-title {
	font-size: 13px;
	font-weight: 700;
	margin: 0 0 0.75rem;
}
.drv-mix {
	display: flex;
	align-items: center;
	gap: 1rem;
}
.drv-donut {
	position: relative;
	width: 128px;
	height: 128px;
	flex: 0 0 auto;
	border-radius: 50%;
	display: grid;
	place-items: center;
}
.drv-donut-hole {
	width: 82px;
	height: 82px;
	border-radius: 50%;
	background: var(--surface-modal, #fff);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
}
.drv-donut-hole b {
	font-size: 21px;
	line-height: 1;
}
.drv-donut-hole span {
	font-size: 10px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-mix-legend {
	flex: 1;
	min-width: 0;
	font-size: 11px;
}
.drv-mix-row {
	display: flex;
	align-items: center;
	gap: 6px;
	margin-bottom: 5px;
}
.drv-mix-row i {
	width: 9px;
	height: 9px;
	border-radius: 2px;
	flex: 0 0 auto;
}
.drv-mix-row span {
	flex: 1;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.drv-trend {
	display: flex;
	align-items: flex-end;
	gap: 4px;
	height: 130px;
}
.drv-trend-col {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	height: 100%;
	font-size: 10px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-trend-bars {
	display: flex;
	align-items: flex-end;
	justify-content: center;
	gap: 1px;
	width: 100%;
	height: 108px;
}
.drv-trend-bars i {
	display: block;
	width: 6px;
	border-radius: 2px 2px 0 0;
}
.drv-bar-present {
	background: #10b981;
}
.drv-bar-leave {
	background: #3b82f6;
}
.drv-bar-absent {
	background: #ef4444;
}
.drv-trend-legend {
	display: flex;
	gap: 0.75rem;
	margin-top: 0.5rem;
	font-size: 10px;
}
.drv-trend-legend span {
	display: flex;
	align-items: center;
	gap: 4px;
}
.drv-trend-legend i {
	width: 8px;
	height: 8px;
	border-radius: 2px;
}
.drv-leaves {
	display: flex;
	flex-direction: column;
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
	font-size: 20px;
	font-weight: 700;
	color: #2563eb;
}
.drv-leave-caption {
	color: var(--ink-gray-6, #6b7280);
	font-size: 11px;
	margin-top: 2px;
}
.drv-leave-track {
	height: 7px;
	margin-top: 6px;
	border-radius: 4px;
	background: #e5e7eb;
	overflow: hidden;
}
.drv-leave-track i {
	display: block;
	height: 100%;
	border-radius: 4px;
	background: linear-gradient(90deg, #3b82f6, #6366f1);
}

/* Pairs and cards */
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
.drv-calendar-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 0.5rem;
	margin-bottom: 0.5rem;
}
.drv-empty {
	color: var(--ink-gray-6, #6b7280);
	font-size: 12px;
	padding: 0.5rem 0;
}
.drv-manual-top,
.drv-overtime-top {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 1rem;
}
.drv-manual-value,
.drv-overtime-value {
	font-size: 30px;
	font-weight: 700;
	line-height: 1;
}
.drv-manual-limit {
	font-size: 16px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-overtime-breakdown {
	display: flex;
	flex-direction: column;
	gap: 3px;
	font-size: 11px;
}
.drv-manual-list {
	margin-top: 0.75rem;
	border-top: 1px solid var(--outline-gray-3, #e5e7eb);
}
.drv-manual-item {
	display: flex;
	align-items: center;
	gap: 0.5rem;
	padding: 0.4rem 0;
	font-size: 11px;
	cursor: pointer;
	border-bottom: 1px solid var(--outline-gray-3, #e5e7eb);
}
.drv-manual-item:hover {
	background: var(--surface-gray-2, #f8fafc);
}
.drv-manual-override {
	color: #b45309;
	font-weight: 600;
}
.drv-kpi-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
	gap: 0.75rem;
}
.drv-kpi-label {
	font-size: 11px;
	color: var(--ink-gray-6, #6b7280);
}
.drv-kpi-value {
	font-size: 22px;
	font-weight: 700;
	margin-top: 2px;
}
.drv-kpi-hint {
	font-size: 10px;
	color: var(--ink-gray-6, #6b7280);
	margin-top: 2px;
}
.drv-legend {
	display: flex;
	flex-wrap: wrap;
	gap: 0.75rem;
	font-size: 10px;
}
.drv-legend-item {
	display: flex;
	align-items: center;
	gap: 4px;
}
.drv-swatch {
	width: 9px;
	height: 9px;
	border-radius: 2px;
	display: inline-block;
}
.drv-months {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
	gap: 0.75rem;
}
.drv-month {
	padding: 0.75rem;
	transition:
		border-color 120ms ease,
		box-shadow 120ms ease,
		opacity 120ms ease;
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
	text-align: center;
	font-size: 9px;
}
.drv-weekdays {
	color: var(--ink-gray-6, #6b7280);
	margin-bottom: 3px;
}
.drv-day {
	position: relative;
	aspect-ratio: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 3px;
}
.drv-clickable {
	cursor: pointer;
}
.drv-dot {
	position: absolute;
	bottom: 1px;
	right: 1px;
	width: 4px;
	height: 4px;
	border-radius: 50%;
}
.drv-dot-late {
	background: #b45309;
}
.drv-dot-early {
	background: #7c3aed;
}
.drv-status-present {
	background: #a7f3d0;
	color: #065f46;
}
.drv-status-work-from-home {
	background: #99f6e4;
	color: #115e59;
}
.drv-status-half-day {
	background: #fde68a;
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
	background: #e2e8f0;
	color: #475569;
}
.drv-status-weekly-off {
	background: #f1f5f9;
	color: #64748b;
}
.drv-status-none {
	background: transparent;
}
.drv-empty-day {
	background: transparent;
}

@media (max-width: 768px) {
	.drv { padding: 0.75rem; }
	.drv-header { margin: -0.75rem 0 0.75rem; padding-top: 0.75rem; }
	.drv-hero {
		flex-direction: column;
		align-items: flex-start;
		gap: 0.85rem;
		padding: 1.1rem 1.15rem;
		border-radius: 12px;
	}
	.drv-hero-avatar { width: 76px !important; height: 76px !important; }
	.drv-hero-name { font-size: 20px; }
	.drv-hero-actions { align-self: stretch; }
	.drv-hero-actions :deep(.btn) { width: 100%; justify-content: center; }
	.drv-hero-art {
		background:
			radial-gradient(circle at 92% 10%, rgb(255 255 255 / 18%) 0 60px, transparent 62px),
			radial-gradient(circle at 78% 110%, rgb(255 255 255 / 10%) 0 90px, transparent 92px);
	}
	.drv-spotlight { grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 0.5rem; }
	.drv-spot { padding: 0.65rem 0.75rem; }
	.drv-spot-value { font-size: 21px; }
	.drv-select, .drv-year, .drv-month-select { width: 100% !important; }
	.drv-pair { grid-template-columns: 1fr; }
	.drv-kpi-grid { grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); }
}
</style>
