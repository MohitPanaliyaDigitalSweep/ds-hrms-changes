<template>
	<div class="dd">
		<div v-if="loading && !data" class="dsd-spinner-wrap">
			<div class="dsd-spinner"></div>
			<span>Loading the day…</span>
		</div>
		<div v-else-if="error" class="dd-state dd-error">{{ error }}</div>
		<div v-else-if="!data" class="dd-state dd-error">No employee selected.</div>

		<template v-else>
			<!-- Blue profile tile + employee identity -->
			<section class="dd-profile">
				<div class="dd-profile-tile">
					<img v-if="data.profile.image" :src="data.profile.image" :alt="data.profile.employee_name" />
					<span v-else>{{ initials(data.profile.employee_name) }}</span>
				</div>
				<div class="dd-profile-info">
						<h2 class="dd-profile-name">{{ data.profile.employee_name }}</h2>
					<div class="dd-profile-meta">
						<span v-if="data.profile.designation">{{ data.profile.designation }}</span>
						<span v-if="data.profile.department"> · {{ data.profile.department }}</span>
						<span v-if="data.profile.shift"> · {{ data.profile.shift }}</span>
					</div>
				</div>
				<div class="dd-profile-badges">
					<span class="dd-status" :class="statusClass(data.day.status)">{{ data.day.status }}</span>
					<span v-if="data.day.late" class="dd-flag dd-flag-late">Late</span>
					<span v-if="data.day.early" class="dd-flag dd-flag-early">Early</span>
				</div>
			</section>

				<!-- KPIs inside the Employee Time Tracking card -->
			<section class="dd-summary">
				<div class="dd-stat">
					<span>First Check-in</span>
					<b>{{ shortTime(data.day.first_in) }}</b>
				</div>
				<div class="dd-stat">
					<span>Last Check-out</span>
					<b>{{ shortTime(data.day.last_out) }}</b>
				</div>
				<div class="dd-stat dd-stat-accent">
					<span>Worked</span>
					<b>{{ workedLabel(data.day.worked_mins) }}</b>
				</div>
				<div class="dd-stat">
					<span>Sessions</span>
					<b>{{ data.day.sessions ?? 0 }}</b>
				</div>
				<div class="dd-stat">
					<span>Out time</span>
					<b>{{ data.day.out_mins ?? 0 }}m</b>
				</div>
				<div class="dd-stat">
					<span>Week total</span>
					<b>{{ workedLabel(data.week_totals.worked_mins) }}</b>
				</div>
			</section>

			<!-- Tabs -->
			<div class="dsd-tabs-head dsd-page-tabs">
				<div class="dsd-tabs" role="tablist">
					<button
						class="dsd-tab"
						:class="{ active: activeTab === 'overview' }"
						role="tab"
						:aria-selected="activeTab === 'overview'"
						@click="activeTab = 'overview'"
					>
						Overview
					</button>
					<button
						class="dsd-tab"
						:class="{ active: activeTab === 'analytics' }"
						role="tab"
						:aria-selected="activeTab === 'analytics'"
						@click="activeTab = 'analytics'"
					>
						Analytics
					</button>
				</div>
			</div>

			<template v-if="activeTab === 'overview'">
			<!-- Left column: Today's Timeline + Weekly Timesheet | Right column: Monthly Calendar -->
			<div class="dd-main-grid">
				<div class="dd-left-col">
				<section class="dd-panel dd-timeline">
					<div class="dd-panel-head">
						<h3>Today's Timeline</h3>
						<span>{{ data.day.pairs?.length || 0 }} sessions</span>
					</div>
					<div v-if="data.day.pairs?.length" class="dd-timeline-list">
						<div v-for="(pair, index) in data.day.pairs" :key="index" class="dd-pair-item">
							<div class="dd-pair">
								<span class="dd-pair-pill dd-pair-in">IN {{ shortTime(pair.in_time) }}</span>
								<span class="dd-pair-arrows"><i>→</i><i>←</i></span>
								<span class="dd-pair-pill dd-pair-out">OUT {{ shortTime(pair.out_time) }}</span>
							</div>
							<div class="dd-pair-duration">
								{{
									pair.in_time && pair.out_time
										? workedLabel(pair.worked_mins) + " worked"
										: pair.in_time ? "Pending checkout" : "No check-in"
								}}
							</div>
						</div>
					</div>
					<div v-else class="dd-empty-inline">No check-in / check-out punches today.</div>
				</section>

				<section class="dd-panel dd-timesheet">
					<div class="dd-panel-head">
						<h3>Weekly Timesheet</h3>
						<div class="dd-week-nav">
							<button v-if="weekOffset" class="dd-reset-link" @click="stepWeek(-weekOffset)">This week</button>
							<span class="dd-week-label">{{ weekRange }}</span>
							<div class="dd-week-arrows">
								<button class="dd-nav-btn" title="Previous week" @click="stepWeek(-1)">‹</button>
								<button class="dd-nav-btn" title="Next week" @click="stepWeek(1)">›</button>
							</div>
						</div>
					</div>
					<div class="dd-progress-wrap">
						<div class="dd-progress-labels">
							<span>Weekly progress · {{ workedLabel(data.week_totals.worked_mins) }} / {{ workedLabel(data.week_totals.target_mins) }}</span>
							<b>{{ weekPct }}%</b>
						</div>
						<div class="dd-progress-track">
							<i :style="{ width: weekPct + '%' }"></i>
						</div>
					</div>
					<table class="dd-table">
						<thead>
							<tr>
								<th>Day</th>
								<th>Check in</th>
								<th>Check out</th>
								<th>Worked</th>
								<th>Sessions</th>
								<th>Out time</th>
								<th>Status</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="row in data.week"
								:key="row.date"
								:class="{ 'dd-today-row': row.is_today }"
							>
								<td>
									<b>{{ dayName(row.date) }}</b>
									<span class="dd-day-num">{{ Number(row.date.slice(8, 10)) }}</span>
								</td>
								<td>{{ shortTime(row.first_in) }}</td>
								<td>{{ shortTime(row.last_out) }}</td>
								<td>{{ row.worked_mins ? workedLabel(row.worked_mins) : "—" }}</td>
								<td>{{ row.sessions || "—" }}</td>
								<td>{{ row.out_mins ? row.out_mins + "m" : "—" }}</td>
								<td>
									<span class="dd-mini-status" :class="statusClass(row.status)">{{ row.status }}</span>
									<span v-if="row.late" class="dd-dot dd-dot-late" title="Late arrival"></span>
									<span v-if="row.early" class="dd-dot dd-dot-early" title="Early exit"></span>
								</td>
							</tr>
						</tbody>
					</table>
				</section>
				</div>

				<section class="dd-panel dd-calendar-panel">
					<div class="dd-panel-head dd-cal-head">
						<div class="dd-nav-group">
							<button class="dd-nav-btn" title="Previous month" @click="stepMonth(-1)">‹</button>
							<button
								ref="calTitleBtn"
								class="dd-cal-title"
								title="Pick year and month"
								@click="openCalPicker"
							>
								◫ {{ data.month.label }} <span>▾</span>
							</button>
							<button class="dd-nav-btn" title="Next month" @click="stepMonth(1)">›</button>
						</div>
						<button v-if="monthOffset" class="dd-reset-link" @click="stepMonth(-monthOffset)">This month</button>
					</div>
					<div class="dd-cal-weekdays">
						<span v-for="(wd, i) in ['M', 'T', 'W', 'T', 'F', 'S', 'S']" :key="i">{{ wd }}</span>
					</div>
					<div class="dd-cal-grid">
						<div
							v-for="(cell, i) in data.month.cells"
							:key="i"
							:class="['dd-cal-cell', cellClass(cell)]"
							:title="cellTooltip(cell)"
						>
							<span v-if="cell.day">{{ cell.day }}</span>
							<i v-if="cell.late" class="dd-cal-flag dd-cal-late" title="Late arrival"></i>
							<i v-if="cell.early" class="dd-cal-flag dd-cal-early" title="Early exit"></i>
						</div>
					</div>
					<div class="dd-cal-legend">
						<span><i style="background: #10b981"></i>Present</span>
						<span><i style="background: #3b82f6"></i>On leave</span>
						<span><i style="background: #fde68a"></i>Half day</span>
						<span><i style="background: #ef4444"></i>Absent</span>
						<span><i style="background: #f59e0b"></i>Late arrival</span>
						<span><i style="background: #8b5cf6"></i>Early exit</span>
					</div>
				</section>
			</div>
			</template>

			<template v-else>
				<div class="dd-analytics-head">
					<div class="dd-period-switch" role="tablist">
						<button
							v-for="opt in periodOptions"
							:key="opt.value"
							:class="{ active: analyticsPeriod === opt.value }"
							@click="analyticsPeriod = opt.value"
						>
							{{ opt.label }}
						</button>
					</div>
					<span class="dd-analytics-range">{{ analytics?.label }}</span>
				</div>

				<div class="dd-analytics-grid">
					<section class="dd-panel">
						<div class="dd-panel-head">
							<h3>Worked hours trend</h3>
							<span>{{ periodTitle }}</span>
						</div>
						<div class="dd-line-wrap">
							<svg :viewBox="`0 0 ${chartWidth} 100`" preserveAspectRatio="none" role="img" aria-label="Worked hours trend">
								<line
									v-for="gy in [20, 40, 60, 80]"
									:key="gy"
									x1="0"
									:x2="chartWidth"
									:y1="gy"
									:y2="gy"
									stroke="#e2ecff"
									stroke-width="0.6"
									vector-effect="non-scaling-stroke"
								/>
								<polygon :points="trendAreaPoints" fill="rgb(37 99 235 / 10%)" />
								<polyline
									:points="trendLinePoints"
									fill="none"
									stroke="#2563eb"
									stroke-width="2"
									stroke-linejoin="round"
									stroke-linecap="round"
									vector-effect="non-scaling-stroke"
								/>
							</svg>
							<div class="dd-trend-dots">
								<span
									v-for="(pt, idx) in trendPoints"
									:key="idx"
									class="dd-trend-dot"
									:style="{ left: pt.x + '%', top: pt.y + '%' }"
									:title="`${pt.label}: ${workedLabel(pt.worked_mins)}`"
								></span>
							</div>
						</div>
						<div class="dd-trend-labels">
							<span v-for="pt in trendPoints" :key="pt.label">{{ pt.label }}</span>
						</div>
					</section>

					<section class="dd-panel">
						<div class="dd-panel-head">
							<h3>Attendance mix</h3>
							<span>{{ analytics?.label }}</span>
						</div>
						<div class="dd-mix-row">
							<div class="dd-mix-donut" :style="{ background: analyticsDonutStyle }">
								<div class="dd-mix-hole"><b>{{ analyticsMixTotal }}</b><span>days</span></div>
							</div>
							<div class="dd-mix-legend">
								<div v-for="part in analyticsMix" :key="part.label">
									<i :style="{ background: part.color }"></i>
									<span>{{ part.label }}</span>
									<b>{{ part.value }}</b>
								</div>
							</div>
						</div>
					</section>
				</div>

				<section class="dd-panel dd-weekly-totals" style="margin-top: 0.9rem">
					<div class="dd-panel-head">
						<h3>Performance summary</h3>
						<span>{{ analytics?.label }}</span>
					</div>
					<div class="dd-summary dd-summary-inside">
						<div class="dd-stat dd-stat-accent"><span>Worked</span><b>{{ workedLabel(analytics?.worked_mins) }}</b></div>
						<div class="dd-stat"><span>Sessions</span><b>{{ analytics?.sessions ?? 0 }}</b></div>
						<div class="dd-stat"><span>Out time</span><b>{{ analytics?.out_mins ?? 0 }}m</b></div>
						<div class="dd-stat"><span>Present days</span><b>{{ analytics?.present_days ?? 0 }}</b></div>
						<div class="dd-stat"><span>Late arrivals</span><b>{{ analytics?.late_days ?? 0 }}</b></div>
						<div class="dd-stat"><span>Early exits</span><b>{{ analytics?.early_days ?? 0 }}</b></div>
					</div>
				</section>
			</template>

			<!-- Modern calendar picker popover -->
			<div
				v-if="calPickerOpen"
				class="dd-cal-pop"
				:style="{ top: calPos.top + 'px', left: calPos.left + 'px' }"
				@click.stop
			>
				<div class="dd-cal-pop-head">
					<button class="dd-nav-btn" title="Previous year" @click="stepPickerYear(-1)">‹</button>
					<b>{{ calPickerYear }}</b>
					<button class="dd-nav-btn" title="Next year" @click="stepPickerYear(1)">›</button>
				</div>
				<div class="dd-cal-pop-grid">
					<button
						v-for="(name, idx) in monthShortNames"
						:key="name"
						class="dd-cal-pop-month"
						:class="{ active: calPickerYear === data.month.year && idx + 1 === data.month.month }"
						@click="choosePickerMonth(idx + 1)"
					>
						{{ name }}
					</button>
				</div>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

const API = "ds_hrms_changes.api.employee_dashboards";
const data = ref(null);
const activeTab = ref("overview");
const analyticsPeriod = ref("month");
const periodOptions = [
	{ label: "Monthly", value: "month" },
	{ label: "Quarterly", value: "quarter" },
	{ label: "Yearly", value: "year" },
];
const weekOffset = ref(0);
const monthOffset = ref(0);
const monthShortNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const calPickerOpen = ref(false);
const calTitleBtn = ref(null);
const calPickerYear = ref(new Date().getFullYear());
const calPos = ref({ top: 0, left: 0 });
const loading = ref(false);
const error = ref("");

function readEmployeeId() {
	return (
		new URLSearchParams(window.location.search).get("employee") ||
		window.localStorage.getItem("daily_employee")
	);
}
const employeeId = ref(readEmployeeId());

const weekPct = computed(() => {
	const t = data.value?.week_totals || {};
	if (!t.target_mins) return 0;
	return Math.min(100, Math.round(((t.worked_mins || 0) / t.target_mins) * 100));
});

const MONTH_MIX_COLORS = {
	Present: "#10b981",
	"Work From Home": "#10b981",
	"On Leave": "#3b82f6",
	"Half Day": "#f59e0b",
	Absent: "#ef4444",
	Holiday: "#94a3b8",
	"Weekly Off": "#cbd5e1",
	"Not Marked": "#cbd5e1",
};
const monthMix = computed(() => {
	const counts = {};
	(data.value?.month?.cells || []).forEach((c) => {
		if (c.empty) return;
		const key = c.status || "Not Marked";
		counts[key] = (counts[key] || 0) + 1;
	});
	return Object.entries(counts)
		.sort((a, b) => b[1] - a[1])
		.map(([label, value]) => ({ label, value, color: MONTH_MIX_COLORS[label] || "#cbd5e1" }));
});
const monthMixTotal = computed(() => monthMix.value.reduce((sum, p) => sum + p.value, 0));
const monthDonutStyle = computed(() => {
	const total = monthMixTotal.value || 1;
	let start = 0;
	const parts = monthMix.value.map((part) => {
		const end = start + (part.value / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});
const MIX_COLORS = {
	Present: "#10b981",
	"Work From Home": "#10b981",
	"On Leave": "#3b82f6",
	"Half Day": "#f59e0b",
	Absent: "#ef4444",
	Other: "#94a3b8",
};
const analytics = computed(() => data.value?.analytics?.[analyticsPeriod.value] || null);
const periodTitle = computed(() => ({
	month: "Weeks this month",
	quarter: "Months this quarter",
	year: "Months this year",
})[analyticsPeriod.value]);
const chartWidth = computed(() => Math.max(12, analytics.value?.series?.length || 1) * 10);
const trendPoints = computed(() => {
	const series = analytics.value?.series || [];
	const width = chartWidth.value;
	const max = Math.max(1, ...series.map((s) => s.worked_mins || 0));
	return series.map((s, i) => ({
		label: s.label,
		worked_mins: s.worked_mins || 0,
		x: ((i * 10 + 5) / width) * 100,
		y: 100 - Math.round(((s.worked_mins || 0) / max) * 82),
	}));
});
const trendLinePoints = computed(() =>
	trendPoints.value.map((p, i) => `${i * 10 + 5},${p.y}`).join(" ")
);
const trendAreaPoints = computed(() => {
	const line = trendLinePoints.value;
	return line ? `5,100 ${line} ${chartWidth.value - 5},100` : "";
});
const analyticsMix = computed(() =>
	(analytics.value?.mix || []).map((part) => ({
		...part,
		color: MIX_COLORS[part.label] || "#94a3b8",
	}))
);
const analyticsMixTotal = computed(() => analyticsMix.value.reduce((s, p) => s + p.value, 0));
const analyticsDonutStyle = computed(() => {
	const total = analyticsMixTotal.value || 1;
	let start = 0;
	const parts = analyticsMix.value.map((part) => {
		const end = start + (part.value / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const weekBars = computed(() => {
	const rows = data.value?.week || [];
	const max = Math.max(1, ...rows.map((r) => r.worked_mins || 0));
	return rows.map((r) => ({
		...r,
		pct: Math.round(((r.worked_mins || 0) / max) * 100),
		title: `${dayName(r.date)}: ${workedLabel(r.worked_mins)}`,
	}));
});

const weekRange = computed(() => {
	const start = data.value?.week_start;
	const end = data.value?.week_end;
	if (!start || !end) return "";
	const [sy, sm, sd] = start.split("-").map(Number);
	const [ey, em, ed] = end.split("-").map(Number);
	return sy === ey && sm === em
		? `${sd} – ${ed} ${monthShort(start)} ${sy}`
		: `${sd} ${monthShort(start)} – ${ed} ${monthShort(end)} ${ey}`;
});

function openCalPicker() {
	calPickerOpen.value = !calPickerOpen.value;
	if (calPickerOpen.value) {
		calPickerYear.value = data.value?.month?.year || new Date().getFullYear();
		const rect = calTitleBtn.value?.getBoundingClientRect();
		if (rect) {
			calPos.value = {
				top: Math.round(rect.bottom + 6),
				left: Math.round(Math.max(8, Math.min(rect.left, window.innerWidth - 236))),
			};
		}
	}
}
function stepPickerYear(delta) {
	calPickerYear.value += delta;
}
function choosePickerMonth(month) {
	setMonth(calPickerYear.value, month);
	calPickerOpen.value = false;
}
function closeCalPickerOnOutside(event) {
	if (!calPickerOpen.value) return;
	const pop = event.target?.closest?.(".dd-cal-pop");
	const btn = event.target?.closest?.(".dd-cal-title");
	if (!pop && !btn) calPickerOpen.value = false;
}

function stepWeek(delta) {
	weekOffset.value += delta;
	load();
}
function stepMonth(delta) {
	monthOffset.value += delta;
	load();
}
function setMonth(year, month) {
	const base = new Date();
	monthOffset.value = (year - base.getFullYear()) * 12 + (month - (base.getMonth() + 1));
	load();
}

function monthShort(value) {
	const [y, m] = String(value).split("-").map(Number);
	return new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" });
}

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${monthShort(value)} ${y}`;
}

function dayName(value) {
	const [y, m, d] = String(value).split("-").map(Number);
	return new Date(y, m - 1, d).toLocaleDateString("en", { weekday: "short" });
}

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
}

function workedLabel(mins) {
	const m = Number(mins || 0);
	return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
}

function statusClass(status) {
	return {
		Present: "st-present",
		"Work From Home": "st-present",
		"Half Day": "st-half",
		"On Leave": "st-leave",
		Absent: "st-absent",
		Holiday: "st-none",
		"Weekly Off": "st-none",
		"Not Marked": "st-none",
	}[status] || "st-none";
}

function cellTooltip(cell) {
	if (cell.empty) return "";
	const [y, m, d] = String(cell.date).split("-").map(Number);
	const date = `${d} ${monthShort(cell.date)} ${y}`;
	const parts = [date, cell.status];
	if (cell.late) parts.push("Late arrival");
	if (cell.early) parts.push("Early exit");
	if (cell.leave_type) parts.push(cell.leave_type);
	return parts.join(" · ");
}

function cellClass(cell) {
	if (cell.empty) return "dd-cell-empty";
	const classes = [`dd-cell-${statusClass(cell.status)}`];
	if (cell.is_today) classes.push("dd-cell-today");
	return classes;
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

async function load() {
	employeeId.value = readEmployeeId();
	if (!employeeId.value) {
		error.value = "No employee selected.";
		return;
	}
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_employee_time_tracking`, {
			employee: employeeId.value,
			week_offset: weekOffset.value,
			month_offset: monthOffset.value,
		});
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
}

onMounted(() => {
	load();
	window.addEventListener("popstate", load);
	window.addEventListener("hashchange", load);
	window.addEventListener("click", closeCalPickerOnOutside);
	window.addEventListener("keydown", (e) => {
		if (e.key === "Escape") calPickerOpen.value = false;
	});
});
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.dd {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	-webkit-overflow-scrolling: touch;
	padding: 1.25rem;
	background: #f4f8ff;
	color: #1e3a8a;
	font-size: 13px;
}
.dd-header {
	position: sticky;
	top: -1.25rem;
	z-index: 10;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 1rem;
	margin: -1.25rem 0 1.25rem;
	padding: 1.25rem 0 0.85rem;
	background: #fff;
	border-bottom: 1px solid #dbe8ff;
}
.dd-title { font-size: 20px; font-weight: 700; margin: 0; color: #1e3a8a; }
.dd-date-pill {
	padding: 4px 12px;
	border-radius: 999px;
	background: #eff6ff;
	color: #2563eb;
	font-size: 11px;
	font-weight: 600;
}
.dd-state { padding: 3rem; text-align: center; }
.dd-error { color: #b91c1c; }

/* Blue profile tile + identity */
.dd-profile {
	display: flex;
	align-items: center;
	gap: 1rem;
	padding: 1rem 1.2rem;
	margin-bottom: 0.9rem;
	border: 1px solid #dbe8ff;
	border-radius: 14px;
	background: #fff;
	box-shadow: 0 2px 10px rgb(37 99 235 / 6%);
}
.dd-profile-tile {
	width: 68px;
	height: 68px;
	border-radius: 12px;
	overflow: hidden;
	flex: 0 0 auto;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, #2563eb, #38bdf8);
	color: #fff;
	font-size: 22px;
	font-weight: 700;
	box-shadow: 0 4px 12px rgb(37 99 235 / 20%);
}
.dd-profile-tile img { width: 100%; height: 100%; object-fit: cover; }
.dd-profile-info { flex: 1; min-width: 0; }
.dd-profile-eyebrow {
	font-size: 9px;
	font-weight: 700;
	letter-spacing: 0.1em;
	color: #3b82f6;
}
.dd-profile-name { margin: 3px 0 2px; font-size: 19px; font-weight: 700; }
.dd-profile-meta { font-size: 11px; color: #64748b; }
.dd-profile-badges { display: flex; flex-wrap: wrap; gap: 6px; }

.dd-status, .dd-flag, .dd-mini-status {
	display: inline-flex;
	align-items: center;
	padding: 3px 9px;
	border-radius: 999px;
	font-size: 10px;
	font-weight: 600;
	white-space: nowrap;
}
.st-present { background: #dcfce7; color: #166534; }
.st-half { background: #fef3c7; color: #92400e; }
.st-leave { background: #dbeafe; color: #1e40af; }
.st-absent { background: #fee2e2; color: #991b1b; }
.st-none { background: #f1f5f9; color: #64748b; }
.dd-flag-late { background: #fef3c7; color: #92400e; }
.dd-flag-early { background: #ede9fe; color: #5b21b6; }

/* Compact summary cards */
.dd-summary {
	display: grid;
	grid-template-columns: repeat(6, minmax(0, 1fr));
	gap: 0.6rem;
	margin-bottom: 1rem;
}
.dd-stat {
	border: 1px solid #dbe8ff;
	border-radius: 10px;
	padding: 0.65rem 0.8rem;
	background: #fff;
	box-shadow: 0 2px 8px rgb(37 99 235 / 4%);
}
.dd-stat-accent { background: #eff6ff; border-color: #bfdbfe; }
.dd-stat span {
	display: block;
	font-size: 9px;
	letter-spacing: 0.05em;
	text-transform: uppercase;
	color: #64748b;
}
.dd-stat b {
	display: block;
	margin-top: 4px;
	font-size: 16px;
	color: #1e3a8a;
	font-variant-numeric: tabular-nums;
}
.dd-stat-accent b { color: #2563eb; }

/* Main two-column grid */
.dd-main-grid {
	display: grid;
	grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
	gap: 0.9rem;
	align-items: start;
}
.dd-panel {
	border: 1px solid #dbe8ff;
	border-radius: 14px;
	background: #fff;
	padding: 1rem 1.1rem;
	box-shadow: 0 2px 10px rgb(37 99 235 / 5%);
}
.dd-panel-head {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
	gap: 0.5rem;
	margin-bottom: 0.85rem;
}
.dd-panel-head h3 { margin: 0; font-size: 14px; font-weight: 700; color: #1e3a8a; }
.dd-panel-head span { font-size: 10px; color: #64748b; }

/* Long blue horizontal progress bar */
.dd-progress-wrap { margin-bottom: 0.9rem; }
.dd-progress-labels {
	display: flex;
	align-items: center;
	justify-content: space-between;
	font-size: 10px;
	color: #64748b;
	margin-bottom: 5px;
}
.dd-progress-labels b { color: #2563eb; font-variant-numeric: tabular-nums; }
.dd-progress-track {
	height: 10px;
	border-radius: 999px;
	background: #e0edff;
	overflow: hidden;
}
.dd-progress-track i {
	display: block;
	height: 100%;
	border-radius: 999px;
	background: linear-gradient(90deg, #2563eb, #38bdf8);
	transition: width 250ms ease;
}

/* Weekly timesheet table */
.dd-table { width: 100%; border-collapse: collapse; font-size: 11px; }
.dd-table th {
	text-align: left;
	padding: 7px 6px;
	font-size: 9px;
	letter-spacing: 0.05em;
	text-transform: uppercase;
	color: #64748b;
	border-bottom: 1px solid #e2ecff;
}
.dd-table td {
	padding: 7px 6px;
	border-bottom: 1px solid #f1f6ff;
	color: #334155;
	font-variant-numeric: tabular-nums;
}
.dd-table tr:last-child td { border-bottom: 0; }
.dd-today-row td { background: #eff6ff; }
.dd-day-num { margin-left: 5px; color: #94a3b8; font-size: 10px; }
.dd-mini-status { padding: 2px 7px; font-size: 9px; }
.dd-dot {
	display: inline-block;
	width: 6px;
	height: 6px;
	border-radius: 50%;
	margin-left: 4px;
}
.dd-dot-late { background: #f59e0b; }
.dd-dot-early { background: #8b5cf6; }

/* Monthly calendar overview */
.dd-cal-weekdays, .dd-cal-grid {
	display: grid;
	grid-template-columns: repeat(7, minmax(0, 1fr));
	gap: 4px;
}
.dd-cal-weekdays {
	margin-bottom: 5px;
	font-size: 9px;
	font-weight: 700;
	text-align: center;
	color: #94a3b8;
}
.dd-cal-cell {
	aspect-ratio: 1;
	border-radius: 7px;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 10px;
	font-weight: 600;
	position: relative;
	background: #f8fbff;
	color: #64748b;
}
.dd-cal-cell.dd-cell-empty { background: transparent; }
.dd-cell-st-present { background: #d1fae5; color: #065f46; }
.dd-cell-st-leave { background: #dbeafe; color: #1e40af; }
.dd-cell-st-half { background: #fef3c7; color: #92400e; }
.dd-cell-st-absent { background: #fee2e2; color: #991b1b; }
.dd-cell-st-none { background: #f1f5f9; color: #64748b; }
.dd-cell-today {
	outline: none;
	border: 1.5px solid #2563eb;
	background: #dbeafe !important;
	color: #1d4ed8 !important;
	font-weight: 700;
}
.dd-cal-flag {
	position: absolute;
	width: 6px;
	height: 6px;
	border-radius: 50%;
	z-index: 1;
}
.dd-cal-late { top: 2px; right: 2px; background: #f59e0b; box-shadow: 0 0 0 1px #fff; }
.dd-cal-early { bottom: 2px; left: 2px; background: #8b5cf6; box-shadow: 0 0 0 1px #fff; }

.dd-left-col { display: flex; flex-direction: column; gap: 0.9rem; min-width: 0; }
.dd-timeline-list { display: flex; flex-wrap: wrap; gap: 0.45rem; }
.dd-pair-item { flex: 0 0 auto; }
.dd-pair {
	display: flex;
	align-items: center;
	gap: 6px;
	font-variant-numeric: tabular-nums;
}
.dd-pair-pill {
	display: inline-block;
	border: 1px solid #bfdbfe;
	border-radius: 8px;
	padding: 0.28rem 0.55rem;
	background: #f8fbff;
	font-size: 11px;
	font-weight: 600;
	line-height: 1.2;
	white-space: nowrap;
}
.dd-pair-in { color: #166534; border-color: #bbf7d0; background: #f0fdf4; }
.dd-pair-out { color: #991b1b; border-color: #fecaca; background: #fef2f2; }
.dd-pair-arrows {
	display: flex;
	flex-direction: column;
	align-items: center;
	line-height: 0.95;
	font-size: 10px;
	font-weight: 700;
	color: #3b82f6;
	font-style: normal;
}
.dd-pair-duration {
	margin-top: 3px;
	text-align: center;
	font-size: 9px;
	font-weight: 700;
	color: #2563eb;
}
.dd-empty-inline { padding: 1rem 0; text-align: center; font-size: 11px; color: #64748b; }
.dd-cal-legend {
	display: flex;
	flex-wrap: wrap;
	gap: 4px 10px;
	margin-top: 0.85rem;
	padding-top: 0.7rem;
	border-top: 1px solid #e2ecff;
	font-size: 9px;
	color: #64748b;
}
.dd-cal-legend span { display: inline-flex; align-items: center; gap: 4px; }
.dd-cal-legend i { width: 7px; height: 7px; border-radius: 2px; }

@media (max-width: 1100px) {
	.dd-summary { grid-template-columns: repeat(3, minmax(0, 1fr)); }
	.dd-main-grid { grid-template-columns: 1fr; }
}
@media (max-width: 768px) {
	.dd { padding: 0.75rem; }
	.dd-header { margin: -0.75rem 0 1rem; padding-top: 0.75rem; }
	.dd-profile { flex-wrap: wrap; }
	.dd-profile-badges { width: 100%; }
	.dd-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
	.dd-panel { padding: 0.85rem; }
	.dd-table { font-size: 10px; }
	.dd-table th, .dd-table td { padding: 6px 4px; }
}
</style>

.dd-summary-inside {
	margin: 0.9rem 0 0;
	padding-top: 0.9rem;
	border-top: 1px solid #dbe8ff;
}
.dd-analytics-grid {
	display: grid;
	grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
	gap: 0.9rem;
	align-items: stretch;
}
.dd-bars {
	display: flex;
	align-items: flex-end;
	gap: 6px;
	height: 150px;
	margin-top: 0.5rem;
}
.dd-bar-col {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	height: 100%;
	gap: 6px;
	font-size: 10px;
	color: #64748b;
}
.dd-bar-track {
	flex: 1;
	width: 100%;
	max-width: 36px;
	display: flex;
	align-items: flex-end;
	border-radius: 6px;
	background: #eff6ff;
	overflow: hidden;
}
.dd-bar-track i {
	display: block;
	width: 100%;
	border-radius: 6px 6px 0 0;
	background: linear-gradient(180deg, #38bdf8, #2563eb);
	transition: height 220ms ease;
}
.dd-mix-row {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 1.25rem;
	min-height: 160px;
}
.dd-mix-donut {
	position: relative;
	width: 132px;
	height: 132px;
	border-radius: 50%;
	flex: 0 0 auto;
	display: grid;
	place-items: center;
}
.dd-mix-hole {
	width: 78px;
	height: 78px;
	border-radius: 50%;
	background: #fff;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
}
.dd-mix-hole b { font-size: 20px; line-height: 1; color: #1e3a8a; }
.dd-mix-hole span { font-size: 9px; color: #64748b; text-transform: uppercase; }
.dd-mix-legend {
	display: flex;
	flex-direction: column;
	gap: 5px;
	font-size: 11px;
}
.dd-mix-legend > div { display: flex; align-items: center; gap: 6px; }
.dd-mix-legend i { width: 9px; height: 9px; border-radius: 2px; flex: 0 0 auto; }
.dd-mix-legend span { flex: 1; color: #475569; }
.dd-mix-legend b { color: #1e3a8a; font-variant-numeric: tabular-nums; }
@media (max-width: 900px) {
	.dd-analytics-grid { grid-template-columns: 1fr; }
}

.dd-nav-group { display: flex; align-items: center; gap: 6px; }
.dd-nav-btn {
	width: 26px;
	height: 26px;
	border: 1px solid #bfdbfe;
	border-radius: 8px;
	background: linear-gradient(180deg, #ffffff, #eff6ff);
	color: #1d4ed8;
	font-size: 16px;
	font-weight: 700;
	line-height: 1;
	cursor: pointer;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 1px 3px rgb(37 99 235 / 10%);
	transition: background 120ms ease, transform 120ms ease, border-color 120ms ease;
}
.dd-nav-btn:hover {
	background: #dbeafe;
	border-color: #93c5fd;
	transform: translateY(-1px);
}
.dd-nav-btn:active { transform: translateY(0); }
.dd-reset-link {
	border: 0;
	background: transparent;
	color: #2563eb;
	font-size: 10px;
	font-weight: 600;
	cursor: pointer;
	margin-left: 6px;
}
.dd-cal-title {
	border: 1px solid #dbeafe;
	border-radius: 8px;
	background: #eff6ff;
	padding: 4px 10px;
	font-size: 11px;
	font-weight: 700;
	color: #1e3a8a;
	cursor: pointer;
	display: inline-flex;
	align-items: center;
	gap: 6px;
	white-space: nowrap;
	transition: border-color 120ms ease, background 120ms ease;
}
.dd-cal-title:hover { border-color: #93c5fd; background: #dbeafe; }
.dd-cal-title span { font-size: 9px; color: #3b82f6; }
.dd-cal-pop {
	position: fixed;
	z-index: 1050;
	width: 222px;
	padding: 0.7rem;
	border: 1px solid #dbeafe;
	border-radius: 12px;
	background: #fff;
	box-shadow: 0 14px 36px rgb(37 99 235 / 14%);
}
.dd-cal-pop-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 2px 4px 0.5rem;
	margin-bottom: 0.45rem;
	border-bottom: 1px solid #eff6ff;
	font-size: 12px;
	font-weight: 700;
	color: #1e3a8a;
}
.dd-cal-pop-grid {
	display: grid;
	grid-template-columns: repeat(3, 1fr);
	gap: 5px;
}
.dd-cal-pop-month {
	border: 1px solid #eff6ff;
	border-radius: 8px;
	padding: 7px 0;
	font-size: 11px;
	font-weight: 600;
	background: #f8fbff;
	color: #475569;
	cursor: pointer;
	transition: background 120ms ease, color 120ms ease, border-color 120ms ease;
}
.dd-cal-pop-month:hover { background: #eff6ff; border-color: #bfdbfe; color: #1d4ed8; }
.dd-cal-pop-month.active {
	background: #dbeafe;
	border-color: #93c5fd;
	color: #1d4ed8;
	font-weight: 700;
}

.dd-week-nav {
	display: flex;
	align-items: center;
	gap: 6px;
}
.dd-week-label {
	font-size: 11px;
	font-weight: 600;
	color: #334155;
	white-space: nowrap;
}
.dd-week-arrows { display: inline-flex; gap: 4px; }

.dd-analytics-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 0.75rem;
	margin-bottom: 0.9rem;
	flex-wrap: wrap;
}
.dd-period-switch {
	display: inline-flex;
	gap: 3px;
	padding: 3px;
	border-radius: 9px;
	background: #e8f1ff;
}
.dd-period-switch button {
	border: 0;
	border-radius: 7px;
	padding: 5px 12px;
	font-size: 11px;
	font-weight: 600;
	background: transparent;
	color: #64748b;
	cursor: pointer;
}
.dd-period-switch button.active { background: #fff; color: #1d4ed8; box-shadow: 0 1px 4px rgb(37 99 235 / 12%); }
.dd-analytics-range { font-size: 11px; font-weight: 600; color: #3b82f6; }
.dd-line-wrap { position: relative; height: 150px; margin-top: 0.5rem; }
.dd-line-wrap svg { width: 100%; height: 100%; overflow: visible; }
.dd-trend-dots { position: absolute; inset: 0; }
.dd-trend-dot {
	position: absolute;
	width: 7px;
	height: 7px;
	margin: -3.5px 0 0 -3.5px;
	border-radius: 50%;
	background: #fff;
	border: 2px solid #2563eb;
}
.dd-trend-labels { display: flex; gap: 3px; margin-top: 6px; }
.dd-trend-labels span { flex: 1; text-align: center; font-size: 9px; color: #64748b; }
