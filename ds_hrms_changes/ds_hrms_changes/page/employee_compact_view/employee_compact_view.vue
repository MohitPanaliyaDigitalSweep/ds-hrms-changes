<template>
	<div class="ecv">
		<header class="ecv-header">
			<div>
				<h1 class="ecv-title">Employee Compact View</h1>
				<p class="ecv-subtitle">
					All HR dashboards on one page &middot; KPIs, charts and calendars
				</p>
			</div>
			<div class="dsd-filters">
				<label class="dsd-label" for="ecv-employee">Employee</label>
				<Select
					id="ecv-employee"
					:options="employeeOptions"
					v-model="selectedEmployee"
					placeholder="Select an employee"
					class="dsd-select dsd-employee"
				/>
				<label class="dsd-label" for="ecv-year">Year</label>
				<Select id="ecv-year" :options="yearOptions" v-model="selectedYear" class="dsd-select" />
				<label class="dsd-label" for="ecv-month">Month</label>
				<Select
					id="ecv-month"
					:options="monthOptions"
					v-model="selectedMonth"
					class="dsd-select"
				/>
				<Button @click="loadAll" :loading="loading">Refresh</Button>
			</div>
		</header>

		<div v-if="loading && !drone" class="ecv-state"><LoadingIndicator /></div>
		<div v-else-if="error" class="ecv-state ecv-error">{{ error }}</div>

		<template v-else-if="drone">
			<!-- Hero -->
			<section class="dsd-hero">
				<div class="dsd-hero-art" aria-hidden="true"></div>
				<div class="dsd-hero-avatar-wrap">
					<Avatar
						:image="drone.profile?.image"
						:label="drone.profile?.employee_name"
						size="3xl"
						class="dsd-hero-avatar"
					/>
					<span
						class="dsd-hero-online"
						:class="drone.profile?.status === 'Active' ? 'is-active' : ''"
					></span>
				</div>
				<div class="dsd-hero-info">
					<div class="dsd-hero-eyebrow">EMPLOYEE SNAPSHOT</div>
					<div class="dsd-hero-name-row">
						<h2 class="dsd-hero-name">{{ drone.profile?.employee_name }}</h2>
						<Badge variant="subtle" :theme="drone.profile?.status === 'Active' ? 'green' : 'gray'">
							{{ drone.profile?.status }}
						</Badge>
					</div>
					<div class="dsd-hero-role">
						{{ drone.profile?.designation || "—" }}
						<span v-if="drone.profile?.department">· {{ drone.profile.department }}</span>
					</div>
					<div class="dsd-hero-chips">
						<span class="dsd-chip">{{ drone.profile?.name }}</span>
						<span v-if="drone.profile?.company" class="dsd-chip">{{ drone.profile.company }}</span>
						<span v-if="drone.profile?.date_of_joining" class="dsd-chip">
							Joined {{ formatDate(drone.profile.date_of_joining) }}
						</span>
						<span class="dsd-chip dsd-chip-accent">{{ drone.year }} · {{ monthLabel }}</span>
					</div>
				</div>
				<div class="dsd-hero-actions">
					<Button variant="outline" @click="openDoc('Employee', drone.profile?.name)">
						Open Employee
					</Button>
				</div>
			</section>

			<section class="dsd-spotlight">
				<div v-for="stat in compactSpotlight" :key="stat.label" class="dsd-spot">
					<div class="ecv-spot-top">
						<span class="dsd-spot-icon" :style="{ background: stat.tint, color: stat.color }">{{ stat.mark }}</span>
						<span class="dsd-spot-label">{{ stat.label }}</span>
					</div>
					<div class="dsd-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="dsd-spot-hint">{{ stat.hint }}</div>
				</div>
			</section>

			<!-- Employee focus: drone view, compacted -->
			<section class="ecv-section">
				<div class="ecv-section-head">
					<h2 class="ecv-section-title">
						Employee focus &middot; {{ drone.year }} &middot; {{ monthLabel }}
					</h2>
					<span class="ecv-section-sub">{{ drone.profile?.employee_name }} ({{ drone.profile?.name }})</span>
				</div>
				<div class="ecv-kpis">
					<div v-for="k in kpiCards" :key="k.label" class="ecv-card">
						<div class="ecv-kpi-label">{{ k.label }}</div>
						<div class="ecv-kpi-value" :style="{ color: k.color }">{{ k.value }}</div>
					</div>
				</div>
				<div class="ecv-panels">
					<div class="ecv-card ecv-panel">
						<h3 class="ecv-panel-title">Attendance split</h3>
						<div class="ecv-donut-row">
							<div class="ecv-donut" :style="{ background: donutStyle }">
								<div class="ecv-donut-hole">{{ splitTotal }}</div>
							</div>
							<ul class="ecv-legend">
								<li v-for="s in splitLegend" :key="s.label">
									<i :style="{ background: s.color }"></i>{{ s.label }}: <b>{{ s.value }}</b>
								</li>
							</ul>
						</div>
					</div>
					<div class="ecv-card ecv-panel">
						<h3 class="ecv-panel-title">Monthly trend</h3>
						<div class="ecv-trend">
							<div v-for="m in trend" :key="m.label" class="ecv-trend-col" :title="m.title">
								<div class="ecv-trend-bars">
									<i class="ecv-trend-present" :style="{ height: m.present + '%' }"></i>
									<i class="ecv-trend-leave" :style="{ height: m.leave + '%' }"></i>
									<i class="ecv-trend-absent" :style="{ height: m.absent + '%' }"></i>
								</div>
								<span>{{ m.label }}</span>
							</div>
						</div>
						<div class="ecv-trend-legend">
							<span><i class="ecv-trend-present"></i>Present</span>
							<span><i class="ecv-trend-leave"></i>On leave</span>
							<span><i class="ecv-trend-absent"></i>Absent</span>
						</div>
					</div>
					<div class="ecv-card ecv-panel">
						<h3 class="ecv-panel-title">Selected month calendar</h3>
						<div class="ecv-cal">
							<div v-for="(wd, i) in weekdays" :key="i" class="ecv-cal-wd">{{ wd }}</div>
							<div v-for="cell in calendar" :key="cell.key" class="ecv-day" :class="cell.class" :title="cell.title">
								{{ cell.day }}
							</div>
						</div>
					</div>
					<div class="ecv-card ecv-panel">
						<h3 class="ecv-panel-title">Leave balance</h3>
						<div v-if="drone.leaves?.length" class="ecv-leaves">
							<div v-for="l in drone.leaves" :key="l.leave_type" class="ecv-leave">
								<div class="ecv-leave-head">
									<span>{{ l.leave_type }}</span><b>{{ l.balance }} / {{ l.allocated }}</b>
								</div>
								<Progress
									:value="Math.min(100, ((l.allocated - l.balance) / (l.allocated || 1)) * 100)"
									label="Used"
								/>
							</div>
						</div>
						<div v-else class="ecv-muted">No leave allocation</div>
					</div>
				</div>
			</section>

			<!-- All employees dashboard, compacted -->
			<section class="ecv-section" v-if="allEmployees">
				<div class="ecv-section-head">
					<h2 class="ecv-section-title">All employees &middot; {{ allEmployees.date }}</h2>
					<span class="ecv-section-sub">{{ allEmployees.kpis?.total_employees }} employees</span>
				</div>
				<div class="ecv-kpis">
					<div v-for="k in allKpis" :key="k.label" class="ecv-card">
						<div class="ecv-kpi-label">{{ k.label }}</div>
						<div class="ecv-kpi-value" :style="{ color: k.color }">{{ k.value }}</div>
					</div>
				</div>
				<div class="ecv-card">
					<h3 class="ecv-panel-title">Today's status distribution</h3>
					<div class="ecv-dist">
						<div v-for="s in allDistribution" :key="s.label" class="ecv-dist-row">
							<span class="ecv-dist-label">{{ s.label }}</span>
							<div class="ecv-dist-track"><i :style="{ width: s.pct + '%', background: s.color }"></i></div>
							<b>{{ s.value }}</b>
						</div>
					</div>
				</div>
			</section>

			<!-- Daily attendance dashboard, compacted -->
			<section class="ecv-section" v-if="daily">
				<div class="ecv-section-head">
					<h2 class="ecv-section-title">Daily attendance &middot; {{ daily.date }}</h2>
					<span class="ecv-section-sub">{{ daily.kpis?.present }} present today</span>
				</div>
				<div class="ecv-kpis">
					<div v-for="k in dailyKpis" :key="k.label" class="ecv-card">
						<div class="ecv-kpi-label">{{ k.label }}</div>
						<div class="ecv-kpi-value" :style="{ color: k.color }">{{ k.value }}</div>
					</div>
				</div>
				<div class="ecv-card" v-if="daily.shifts?.length">
					<h3 class="ecv-panel-title">Shifts</h3>
					<div class="ecv-shifts">
						<span v-for="s in daily.shifts" :key="s.name" class="ecv-badge">{{ s.name }}</span>
					</div>
				</div>
			</section>

			<div class="ecv-links">
				<a :href="'/desk/dashboard-view/Employee Drone View'">Full Drone View</a>
				<a :href="'/desk/dashboard-view/Daily Attendance Dashboard'">Daily Attendance</a>
				<a :href="'/desk/dashboard-view/All Employees Dashboard'">All Employees</a>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { Avatar, Badge, Button, LoadingIndicator, Progress, Select } from "frappe-ui";

const DRONE_API = "ds_hrms_changes.api.employee_drone_view";
const DASH_API = "ds_hrms_changes.api.employee_dashboards";

const employees = ref([]);
const years = ref([]);
const selectedEmployee = ref(null);
const selectedYear = ref(String(new Date().getFullYear()));
const selectedMonth = ref("0");
const drone = ref(null);
const allEmployees = ref(null);
const daily = ref(null);
const loading = ref(false);
const error = ref("");

const employeeOptions = computed(() =>
	employees.value.map((e) => ({ label: `${e.employee_name} (${e.name})`, value: e.name }))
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
	Number(selectedMonth.value) ? monthOptions[Number(selectedMonth.value)].label : "Full year"
);
const weekdays = ["M", "T", "W", "T", "F", "S", "S"];

const statusColors = {
	Present: "#0f9d58",
	"Work From Home": "#14b8a6",
	"Half Day": "#d97706",
	"On Leave": "#2563eb",
	Absent: "#dc2626",
	"Weekly Off": "#9ca3af",
	Holiday: "#d1d5db",
};
const fallbackColor = "#9ca3af";

function statusClass(status) {
	return `ecv-s-${String(status || "none").toLowerCase().replace(/\s+/g, "-")}`;
}

const compactSpotlight = computed(() => {
	const k = drone.value?.kpis || {};
	return [
		{ label: "Attendance", value: `${k.attendance_rate ?? 0}%`, hint: "of working days", mark: "✓", color: "#047857", tint: "#d1fae5" },
		{ label: "Present days", value: k.present ?? 0, hint: `${k.late_entries ?? 0} late entries`, mark: "◉", color: "#0f766e", tint: "#ccfbf1" },
		{ label: "Hours logged", value: k.total_hours ?? 0, hint: `avg ${k.avg_hours ?? 0}h / day`, mark: "◷", color: "#1d4ed8", tint: "#dbeafe" },
		{ label: "Leave balance", value: (drone.value?.leaves || []).reduce((sum, l) => sum + (l.balance || 0), 0), hint: "days remaining", mark: "✈", color: "#7c3aed", tint: "#ede9fe" },
		{ label: "On leave", value: k.on_leave ?? 0, hint: `${k.absent ?? 0} absent`, mark: "◔", color: "#b45309", tint: "#fef3c7" },
		{ label: "Overtime", value: drone.value?.overtime?.overall_score ?? 0, hint: `${drone.value?.overtime?.total_minutes ?? 0} minutes`, mark: "＋", color: "#be123c", tint: "#ffe4e6" },
	];
});

function formatDate(value) {
	if (!value) return "";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

const kpiCards = computed(() => {
	const k = drone.value?.kpis || {};
	return [
		{ label: "Present", value: k.present, color: "#0f9d58" },
		{ label: "Half day", value: k.half_day, color: "#b7791f" },
		{ label: "Absent", value: k.absent, color: "#dc2626" },
		{ label: "On leave", value: k.on_leave, color: "#2563eb" },
		{ label: "Late", value: k.late_entries, color: "#b45309" },
		{ label: "Early", value: k.early_exits, color: "#7c3aed" },
		{ label: "Hours", value: k.total_hours, color: "#0f766e" },
		{ label: "Attendance %", value: `${k.attendance_rate || 0}%`, color: "#1d4ed8" },
	];
});

const splitLegend = computed(() => {
	const counts = {};
	Object.values(drone.value?.month_events || {}).forEach((ev) => {
		counts[ev.status] = (counts[ev.status] || 0) + 1;
	});
	return Object.entries(counts)
		.sort((a, b) => b[1] - a[1])
		.map(([label, value]) => ({ label, value, color: statusColors[label] || fallbackColor }));
});
const splitTotal = computed(() => splitLegend.value.reduce((sum, s) => sum + s.value, 0));
const donutStyle = computed(() => {
	const total = splitTotal.value || 1;
	let start = 0;
	const parts = splitLegend.value.map((s) => {
		const end = start + (s.value / total) * 100;
		const part = `${s.color} ${start}% ${end}%`;
		start = end;
		return part;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const trend = computed(() => {
	const months = Array.from({ length: 12 }, (_, i) => ({
		label: new Date(2000, i, 1).toLocaleDateString("en", { month: "short" }),
		present: 0,
		leave: 0,
		absent: 0,
	}));
	Object.entries(drone.value?.events || {}).forEach(([date, ev]) => {
		const index = Number(date.slice(5, 7)) - 1;
		if (!months[index]) return;
		if (ev.status === "Present" || ev.status === "Work From Home") months[index].present++;
		else if (ev.status === "On Leave") months[index].leave++;
		else if (ev.status === "Absent") months[index].absent++;
	});
	const max = Math.max(1, ...months.flatMap((m) => [m.present, m.leave, m.absent]));
	return months.map((m) => ({
		...m,
		present: (m.present / max) * 100,
		leave: (m.leave / max) * 100,
		absent: (m.absent / max) * 100,
		title: `Present ${Math.round(m.present)}% · Leave ${Math.round(m.leave)}% · Absent ${Math.round(m.absent)}%`,
	}));
});

const calendar = computed(() => {
	const year = Number(selectedYear.value);
	const month = Number(selectedMonth.value) || new Date().getMonth() + 1;
	const total = new Date(year, month, 0).getDate();
	const offset = (new Date(year, month - 1, 1).getDay() + 6) % 7;
	const cells = Array.from({ length: offset }, (_, i) => ({ key: `pad-${i}`, empty: true }));
	for (let day = 1; day <= total; day++) {
		const key = `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
		const ev = drone.value?.events?.[key];
		cells.push({
			day,
			key,
			class: statusClass(ev?.status),
			title: ev ? `${ev.status}${ev.late ? " · Late" : ""}${ev.early ? " · Early" : ""}` : "—",
		});
	}
	return cells;
});

const allKpis = computed(() => {
	const k = allEmployees.value?.kpis || {};
	return [
		{ label: "Total", value: k.total_employees, color: "#1f2937" },
		{ label: "Present", value: k.present, color: "#0f9d58" },
		{ label: "On leave", value: k.on_leave, color: "#2563eb" },
		{ label: "Absent", value: k.absent, color: "#dc2626" },
		{ label: "Not marked", value: k.not_marked, color: "#9ca3af" },
		{ label: "Departments", value: k.departments, color: "#7c3aed" },
	];
});
const allDistribution = computed(() => {
	const k = allEmployees.value?.kpis || {};
	const total = k.total_employees || 1;
	return [
		{ label: "Present", value: k.present || 0, color: "#0f9d58" },
		{ label: "On leave", value: k.on_leave || 0, color: "#2563eb" },
		{ label: "Absent", value: k.absent || 0, color: "#dc2626" },
		{ label: "Not marked", value: k.not_marked || 0, color: "#9ca3af" },
	].map((s) => ({ ...s, pct: (s.value / total) * 100 }));
});

const dailyKpis = computed(() => {
	const k = daily.value?.kpis || {};
	return [
		{ label: "Present", value: k.present, color: "#0f9d58" },
		{ label: "On leave", value: k.on_leave, color: "#2563eb" },
		{ label: "Absent", value: k.absent, color: "#dc2626" },
		{ label: "Late", value: k.late_entries, color: "#b45309" },
		{ label: "Early", value: k.early_exits, color: "#7c3aed" },
		{ label: "Half day", value: k.half_day, color: "#d97706" },
	];
});

async function loadDrone() {
	if (!selectedEmployee.value || !selectedYear.value) return;
	drone.value = await window.frappe.xcall(`${DRONE_API}.get_drone_view`, {
		employee: selectedEmployee.value,
		year: Number(selectedYear.value),
		month: Number(selectedMonth.value),
	});
}

async function loadAll() {
	loading.value = true;
	error.value = "";
	try {
		await Promise.all([
			loadDrone(),
			window.frappe.xcall(`${DASH_API}.get_all_employees_dashboard`).then((d) => (allEmployees.value = d)),
			window.frappe.xcall(`${DASH_API}.get_daily_dashboard`).then((d) => (daily.value = d)),
		]);
	} catch (e) {
		error.value = e?.message || "Could not load the dashboards";
		drone.value = null;
	} finally {
		loading.value = false;
	}
}

onMounted(async () => {
	try {
		const [options, yearList] = await Promise.all([
			window.frappe.xcall(`${DRONE_API}.get_employee_options`),
			window.frappe.xcall(`${DRONE_API}.get_years`),
		]);
		employees.value = options || [];
		years.value = yearList || [];
		const fromOtherDashboard = window.localStorage.getItem("drone_employee");
		const own = employees.value.find(
			(e) => e.name === fromOtherDashboard || e.user_id === window.frappe.session.user
		);
		selectedEmployee.value = own?.name || employees.value[0]?.name || null;
	} catch (e) {
		error.value = e?.message || "Could not load the employee list";
	}
	await loadAll();
});

watch([selectedEmployee, selectedYear, selectedMonth], loadAll);
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.ecv {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	padding: 1.25rem;
	color: var(--ink-gray-8, #1f2937);
	font-size: 13px;
}
@media (max-width: 768px) {
	.ecv { padding: 0.75rem; }
	.ecv .dsd-filters .dsd-select { width: 100%; }
	.ecv .dsd-filters .dsd-employee { width: 100%; }
	.ecv-panels { grid-template-columns: 1fr; }
}
.ecv-header { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1rem; align-items: flex-end; margin-bottom: 1rem; }
.ecv-title { font-size: 20px; font-weight: 700; margin: 0; }
.ecv-subtitle { font-size: 12px; color: var(--text-muted, #6b7280); margin: 4px 0 0; }
.ecv-filters { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
.ecv-label { font-size: 12px; font-weight: 600; }
.ecv-employee-select { width: 240px; }
.ecv-small-select { width: 110px; }
.ecv-state { padding: 2rem; text-align: center; }
.ecv-error { color: #dc2626; }
.ecv-section { margin-bottom: 1.5rem; }
.ecv-section-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.5rem; }
.ecv-section-title { font-size: 15px; font-weight: 700; margin: 0; }
.ecv-section-sub { font-size: 12px; color: var(--text-muted, #6b7280); }
.ecv-kpis { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 0.5rem; margin-bottom: 0.75rem; }
.ecv-card { border: 1px solid var(--border-color, #e5e7eb); border-radius: 8px; padding: 0.75rem; background: var(--card-bg, #fff); }
.ecv-kpi-label { font-size: 11px; color: var(--text-muted, #6b7280); }
.ecv-kpi-value { font-size: 20px; font-weight: 700; }
.ecv-panels { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 0.75rem; }
.ecv-panel-title { font-size: 13px; font-weight: 700; margin: 0 0 0.5rem; }
.ecv-donut-row { display: flex; gap: 1rem; align-items: center; }
.ecv-donut { width: 130px; height: 130px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex: 0 0 auto; }
.ecv-donut-hole { width: 78px; height: 78px; border-radius: 50%; background: var(--card-bg, #fff); display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 18px; }
.ecv-legend { list-style: none; margin: 0; padding: 0; font-size: 12px; }
.ecv-legend li { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; }
.ecv-legend i, .ecv-trend-legend i { width: 9px; height: 9px; border-radius: 2px; display: inline-block; }
.ecv-trend { display: flex; align-items: flex-end; gap: 4px; height: 130px; }
.ecv-trend-col { flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; font-size: 10px; }
.ecv-trend-bars { display: flex; align-items: flex-end; gap: 1px; height: 110px; width: 100%; justify-content: center; }
.ecv-trend-bars i { width: 6px; border-radius: 2px 2px 0 0; display: block; }
.ecv-trend-present, .ecv-trend-legend .ecv-trend-present { background: #0f9d58; }
.ecv-trend-leave, .ecv-trend-legend .ecv-trend-leave { background: #2563eb; }
.ecv-trend-absent, .ecv-trend-legend .ecv-trend-absent { background: #dc2626; }
.ecv-trend-legend { display: flex; gap: 0.75rem; font-size: 11px; margin-top: 0.5rem; }
.ecv-trend-legend span { display: flex; align-items: center; gap: 4px; }
.ecv-cal { display: grid; grid-template-columns: repeat(7, 1fr); gap: 3px; }
.ecv-cal-wd { font-size: 10px; text-align: center; color: var(--text-muted, #6b7280); }
.ecv-day { aspect-ratio: 1; border-radius: 4px; display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: 600; }
.ecv-s-present { background: #d1fae5; color: #065f46; }
.ecv-s-work-from-home { background: #a7f3d0; color: #065f46; }
.ecv-s-half-day { background: #fef3c7; color: #92400e; }
.ecv-s-on-leave { background: #bfdbfe; color: #1e40af; }
.ecv-s-absent { background: #fecaca; color: #991b1b; }
.ecv-s-holiday, .ecv-s-weekly-off { background: #e5e7eb; color: #4b5563; }
.ecv-leaves { display: flex; flex-direction: column; gap: 0.75rem; }
.ecv-leave-head { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; }
.ecv-muted { font-size: 12px; color: var(--text-muted, #6b7280); }
.ecv-dist-row { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 6px; font-size: 12px; }
.ecv-dist-label { width: 90px; }
.ecv-dist-track { flex: 1; height: 8px; border-radius: 4px; background: #e5e7eb; overflow: hidden; }
.ecv-dist-track i { display: block; height: 100%; }
.ecv-shifts { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.ecv-badge { border: 1px solid var(--border-color, #e5e7eb); border-radius: 12px; padding: 2px 8px; font-size: 11px; }
.ecv-links { display: flex; flex-wrap: wrap; gap: 1rem; padding-top: 0.5rem; }
.ecv-links a { color: var(--primary, #2563eb); font-size: 13px; text-decoration: none; }
.ecv-links a:hover { text-decoration: underline; }
</style>
