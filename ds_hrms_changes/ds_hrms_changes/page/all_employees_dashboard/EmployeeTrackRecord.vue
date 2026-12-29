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
						<h3>{{ selectedIso() === todayIsoLocal() ? "Today's Timeline" : "Timeline · " + formatDate(selectedIso()) }}</h3>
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
					<div v-else class="dd-empty-inline">No check-in / check-out punches on {{ formatDate(selectedIso()) }}.</div>
				</section>

				<section class="dd-panel dd-timesheet">
					<div class="dd-panel-head">
						<h3>Weekly Timesheet</h3>
						<div class="dd-view-toggle" role="tablist" aria-label="Weekly view">
							<button :class="{ active: weekView === 'table' }" @click="weekView = 'table'">Table</button>
							<button :class="{ active: weekView === 'bars' }" @click="weekView = 'bars'">Bars</button>
						</div>
						<div class="dd-week-nav">
							<button v-if="!weekOffset" class="dd-reset-link" @click="stepWeek(-weekOffset)">This week</button>
							<button class="dd-plain-arrow" title="Previous week" @click="stepWeek(-1)">‹</button>
							<button class="dd-week-label dd-week-label-btn" :title="'Focus ' + weekRange" @click="selectWeekDay(weekStartIso)">{{ weekRange }}</button>
							<button class="dd-plain-arrow" title="Next week" @click="stepWeek(1)">›</button>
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
					<div v-if="weekView === 'bars'" class="dd-week-bars">
						<div
							v-for="bar in weekBars"
							:key="bar.date"
							class="dd-week-bar-col"
							:class="{ 'dd-week-bar-selected': bar.date === selectedIso() }"
							:title="bar.title + ' — click to show this day'"
							@click="selectWeekDay(bar.date)"
						>
							<b class="dd-week-bar-val">{{ bar.worked_mins ? workedLabel(bar.worked_mins) : "" }}</b>
							<div class="dd-week-bar-track"><i :style="{ height: bar.pct + '%' }"></i></div>
							<span>{{ dayName(bar.date) }}</span>
						</div>
					</div>
					<table v-else class="dd-table">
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
								class="dd-week-row"
								:class="{ 'dd-today-row': row.is_today, 'dd-selected-row': row.date === selectedIso() }"
								:title="'Show timeline for ' + formatDate(row.date)"
								@click="selectWeekDay(row.date)"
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
					<h3>Monthly Overview</h3>
					<div class="dd-week-nav">
						<button v-if="!monthOffset" class="dd-reset-link" @click="stepMonth(-monthOffset)">This month</button>
						<button class="dd-plain-arrow" title="Previous month" @click="stepMonth(-1)">‹</button>
						<button class="dd-week-label dd-week-label-btn" :title="'Show ' + data.month.label" @click="goToDate(monthStartIso)">{{ data.month.label }}</button>
						<button class="dd-plain-arrow" title="Next month" @click="stepMonth(1)">›</button>
					</div>
				</div>
					<div class="dd-cal-weekdays">
						<span v-for="(wd, i) in ['M', 'T', 'W', 'T', 'F', 'S', 'S']" :key="i">{{ wd }}</span>
					</div>
					<div class="dd-cal-grid">
						<div
							v-for="(cell, i) in data.month.cells"
							:key="i"
							:class="['dd-cal-cell', cellClass(cell), { 'dd-cal-selected': !cell.empty && cell.date === selectedIso(), 'dd-cal-clickable': !cell.empty && cell.date }]"
							:title="cell.empty ? '' : cellTooltip(cell) + ' — click to show this day'"
							@click="selectCalendarDay(cell)"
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
				<section class="dd-panel dd-year-chart">
					<div class="dd-panel-head">
						<h3>Monthly Trend · {{ data.month.year }}</h3>
						<span>average worked hours per day</span>
					</div>
					<div class="dd-year-bars">
						<div v-for="pt in yearTrend" :key="pt.label" class="dd-year-col" :title="pt.title">
							<b class="dd-year-val">{{ pt.worked_mins ? workedLabel(pt.worked_mins) : "" }}</b>
							<div class="dd-year-track"><i :style="{ height: pt.pct + '%' }"></i></div>
							<span>{{ pt.label }}</span>
						</div>
					</div>
				</section>
			</template>

		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";

const API = "ds_hrms_changes.api.employee_dashboards";
const data = ref(null);
const loading = ref(false);
const error = ref("");
const activeTab = ref("overview");
const weekOffset = ref(0);
const weekView = ref("table");
const monthOffset = ref(0);
function readEmployeeId() {
	return (
		new URLSearchParams(window.location.search).get("employee") ||
		window.localStorage.getItem("daily_employee")
	);
}
function readDateParam() {
	const params = new URLSearchParams(window.location.search);
	const value = params.get("date");
	if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return undefined;
	const today = new Date();
	const todayIso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(
		today.getDate()
	).padStart(2, "0")}`;
	return value <= todayIso ? value : undefined;
}
// Props are the source of truth when embedded; the standalone page falls back to the URL/localStorage.
const props = defineProps({ employee: { type: String, default: "" }, date: { type: String, default: "" } });
const emit = defineEmits(["date-change"]);
const localEmployeeId = ref(readEmployeeId());
const employeeId = computed(() => props.employee || localEmployeeId.value);
const yearTrend = computed(() => {
	const series = data.value?.analytics?.year?.series || [];
	const max = Math.max(1, ...series.map((s) => s.avg_worked_mins || 0));
	return series.map((s) => ({
		label: s.label,
		worked_mins: s.avg_worked_mins || 0,
		pct: Math.round(((s.avg_worked_mins || 0) / max) * 100),
		title: `${s.label}: avg ${workedLabel(s.avg_worked_mins)} (${workedLabel(s.worked_mins)} total)`,
	}));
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

const weekStartIso = computed(() => data.value?.week_start || selectedIso());
const monthStartIso = computed(() => {
	const label = data.value?.month?.label;
	const m = data.value?.month;
	if (m && m.year && m.month) return isoOf(m.year, m.month, 1);
	const sel = selectedIso();
	return sel ? sel.slice(0, 8) + "01" : sel;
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

function isoOf(y, m, d) {
	return `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}
function todayIsoLocal() {
	const t = new Date();
	return isoOf(t.getFullYear(), t.getMonth() + 1, t.getDate());
}
function selectedIso() {
	return props.date || readDateParam() || todayIsoLocal();
}
function goToDate(iso) {
	if (!iso || iso > todayIsoLocal()) return;
	const base = new Date(`${selectedIso()}T00:00:00`);
	if (isNaN(base)) return;
	const [sy, sm] = selectedIso().split("-").map(Number);
	const [ty, tm] = iso.split("-").map(Number);
	weekOffset.value = 0;
	monthOffset.value = (ty - sy) * 12 + (tm - sm);
	emit("date-change", iso);
	load();
}
function selectWeekDay(date) {
	if (!date) return;
	const base = new Date(`${selectedIso()}T00:00:00`);
	const target = new Date(`${date}T00:00:00`);
	if (isNaN(base) || isNaN(target)) return;
	const monday = (d) => { const x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
	const diffWeeks = Math.round((monday(target) - monday(base)) / (7 * 86400000));
	weekOffset.value += diffWeeks;
	load();
}
function selectCalendarDay(cell) {
	if (!cell || cell.empty || !cell.date) return;
	goToDate(cell.date);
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
	if (!props.employee) localEmployeeId.value = readEmployeeId();
	if (!employeeId.value) {
		error.value = "No employee selected.";
		return;
	}
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_employee_time_tracking`, {
			employee: employeeId.value,
			date: props.date || readDateParam(),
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

watch(
	() => [props.employee, props.date],
	() => {
		weekOffset.value = 0;
		monthOffset.value = 0;
		load();
	}
);

onMounted(() => {
	load();
	if (!props.employee) {
		window.addEventListener("popstate", load);
		window.addEventListener("hashchange", load);
	}
});

onUnmounted(() => {
	window.removeEventListener("popstate", load);
	window.removeEventListener("hashchange", load);
});

</script>

<style scoped>
.dd {
	box-sizing: border-box;
	height: 100%;
	min-height: 0;
	overflow-y: auto;
	overscroll-behavior: contain;
	-webkit-overflow-scrolling: touch;
	padding: 1.25rem;
	background: var(--surface-gray-2, #f8fbff);
	color: var(--ink-gray-8, #1e293b);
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
	background: var(--card-bg, #fff);
	border-bottom: 1px solid var(--outline-gray-2, #e5e7eb);
}
.dd-title { font-size: 20px; font-weight: 700; margin: 0; color: var(--ink-gray-8, #1e293b); }
.dd-date-pill {
	padding: 4px 12px;
	border-radius: 999px;
	background: rgb(59 130 246 / 0.10);
	color: var(--ds-accent, #2563eb);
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
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 14px;
	background: var(--card-bg, #fff);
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
.dd-profile-meta { font-size: 11px; color: var(--ink-gray-6, #64748b); }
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
.st-leave { background: rgb(59 130 246 / 0.18); color: #1e40af; }
.st-absent { background: #fee2e2; color: #991b1b; }
.st-none { background: #f1f5f9; color: var(--ink-gray-6, #64748b); }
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
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 10px;
	padding: 0.65rem 0.8rem;
	background: var(--card-bg, #fff);
	box-shadow: 0 2px 8px rgb(37 99 235 / 4%);
}
.dd-stat-accent { background: rgb(59 130 246 / 0.10); border-color: var(--outline-gray-2, #e5e7eb); }
.dd-stat span {
	display: block;
	font-size: 9px;
	letter-spacing: 0.05em;
	text-transform: uppercase;
	color: var(--ink-gray-6, #64748b);
}
.dd-stat b {
	display: block;
	margin-top: 4px;
	font-size: 16px;
	color: var(--ink-gray-8, #1e293b);
	font-variant-numeric: tabular-nums;
}
.dd-stat-accent b { color: var(--ds-accent, #2563eb); }

/* Main two-column grid */
.dd-main-grid {
	display: grid;
	grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr);
	gap: 0.9rem;
	align-items: start;
}
.dd-panel {
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 14px;
	background: var(--card-bg, #fff);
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
.dd-panel-head h3 { margin: 0; font-size: 14px; font-weight: 700; color: var(--ink-gray-8, #1e293b); }
.dd-panel-head span { font-size: 10px; color: var(--ink-gray-6, #64748b); }

/* Long blue horizontal progress bar */
.dd-progress-wrap { margin-bottom: 0.9rem; }
.dd-progress-labels {
	display: flex;
	align-items: center;
	justify-content: space-between;
	font-size: 10px;
	color: var(--ink-gray-6, #64748b);
	margin-bottom: 5px;
}
.dd-progress-labels b { color: var(--ds-accent, #2563eb); font-variant-numeric: tabular-nums; }
.dd-progress-track {
	height: 10px;
	border-radius: 999px;
	background: var(--surface-gray-3, #e5e7eb);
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
	color: var(--ink-gray-6, #64748b);
	border-bottom: 1px solid var(--outline-gray-2, #e5e7eb);
}
.dd-table td {
	padding: 7px 6px;
	border-bottom: 1px solid var(--outline-gray-2, #e5e7eb);
	color: var(--ink-gray-8, #1e293b);
	font-variant-numeric: tabular-nums;
}
.dd-table tr:last-child td { border-bottom: 0; }
.dd-today-row td { background: rgb(59 130 246 / 0.10); }
.dd-day-num { margin-left: 5px; color: var(--ink-gray-4, #94a3b8); font-size: 10px; }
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
	color: var(--ink-gray-4, #94a3b8);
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
	background: var(--surface-gray-2, #f8fbff);
	color: var(--ink-gray-6, #64748b);
}
.dd-cal-cell.dd-cell-empty { background: transparent; }
.dd-cell-st-present { background: #d1fae5; color: #065f46; }
.dd-cell-st-leave { background: rgb(59 130 246 / 0.18); color: #1e40af; }
.dd-cell-st-half { background: #fef3c7; color: #92400e; }
.dd-cell-st-absent { background: #fee2e2; color: #991b1b; }
.dd-cell-st-none { background: #f1f5f9; color: var(--ink-gray-6, #64748b); }
.dd-cell-today {
	outline: none;
	border: 1.5px solid #2563eb;
	background: rgb(59 130 246 / 0.18) !important;
	color: var(--ds-accent, #2563eb) !important;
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
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 8px;
	padding: 0.28rem 0.55rem;
	background: var(--surface-gray-2, #f8fbff);
	font-size: 11px;
	font-weight: 600;
	line-height: 1.2;
	white-space: nowrap;
}
.dd-pair-in { color: #166534; border-color: var(--outline-gray-2, #e5e7eb); background: #f0fdf4; }
.dd-pair-out { color: #991b1b; border-color: var(--outline-gray-2, #e5e7eb); background: #fef2f2; }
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
	color: var(--ds-accent, #2563eb);
}
.dd-empty-inline { padding: 1rem 0; text-align: center; font-size: 11px; color: var(--ink-gray-6, #64748b); }
.dd-cal-legend {
	display: flex;
	flex-wrap: wrap;
	gap: 4px 10px;
	margin-top: 0.85rem;
	padding-top: 0.7rem;
	border-top: 1px solid var(--outline-gray-2, #e5e7eb);
	font-size: 9px;
	color: var(--ink-gray-6, #64748b);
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

.dd-summary-inside {
	margin: 0.9rem 0 0;
	padding-top: 0.9rem;
	border-top: 1px solid var(--outline-gray-2, #e5e7eb);
}
.dd-nav-group { display: flex; align-items: center; gap: 6px; }
.dd-nav-btn {
	width: 26px;
	height: 26px;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 8px;
	background: linear-gradient(180deg, #ffffff, #eff6ff);
	color: var(--ds-accent, #2563eb);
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
	background: rgb(59 130 246 / 0.18);
	border-color: #93c5fd;
	transform: translateY(-1px);
}
.dd-nav-btn:active { transform: translateY(0); }
.dd-reset-link {
	border: 0;
	background: transparent;
	color: var(--ds-accent, #2563eb);
	font-size: 10px;
	font-weight: 600;
	cursor: pointer;
	margin-left: 6px;
}
.dd-cal-head { align-items: center; }

/* Week / month navigation: ‹ label › at the end of the card, vertically centered */
.dd-timesheet .dd-panel-head,
.dd-cal-head {
	min-height: 38px;
	align-items: center;
}
.dd-timesheet .dd-panel-head h3,
.dd-cal-head h3 {
	display: flex;
	align-items: center;
	margin: 0;
}
.dd-week-nav {
	display: inline-flex;
	align-items: center;
	gap: 8px;
	margin-left: auto;
	white-space: nowrap;
}
.dd-week-label {
	font-size: 11px;
	font-weight: 600;
	color: var(--ink-gray-8, #1e293b);
	white-space: nowrap;
}
.dd-plain-arrow {
	border: 0;
	background: transparent;
	color: var(--ds-accent, #2563eb);
	font-size: 20px;
	font-weight: 700;
	line-height: 1;
	padding: 2px 5px;
	cursor: pointer;
	box-shadow: none;
}
.dd-plain-arrow:hover { color: var(--ds-accent, #2563eb); background: transparent; }
.dd-view-toggle {
	display: inline-flex;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 8px;
	overflow: hidden;
	background: var(--surface-gray-2, #f8fbff);
}
.dd-view-toggle button {
	border: 0;
	background: transparent;
	color: var(--ink-gray-6, #64748b);
	font-size: 11px;
	font-weight: 600;
	line-height: 1;
	padding: 6px 12px;
	cursor: pointer;
}
.dd-view-toggle button.active { background: #2563eb; color: #fff; }
.dd-week-bars {
	display: grid;
	grid-template-columns: repeat(7, minmax(0, 1fr));
	gap: 10px;
	align-items: end;
	height: 190px;
	padding: 0.25rem 0.25rem 0;
}
.dd-week-bar-col {
	display: flex;
	flex-direction: column;
	align-items: center;
	height: 100%;
	gap: 6px;
	min-width: 0;
}
.dd-week-bar-val {
	font-size: 10px;
	color: var(--ds-accent, #2563eb);
	white-space: nowrap;
	min-height: 13px;
	font-variant-numeric: tabular-nums;
}
.dd-week-bar-track {
	flex: 1;
	width: 100%;
	max-width: 44px;
	display: flex;
	align-items: flex-end;
	border-radius: 8px 8px 0 0;
	background: rgb(59 130 246 / 0.10);
	overflow: hidden;
}
.dd-week-bar-track i {
	display: block;
	width: 100%;
	min-height: 3px;
	border-radius: 8px 8px 0 0;
	background: linear-gradient(180deg, #38bdf8, #2563eb);
	transition: height 250ms ease;
}
.dd-week-bar-col:hover .dd-week-bar-track i { background: linear-gradient(180deg, #60a5fa, #1d4ed8); }
.dd-week-bar-col > span { font-size: 10px; font-weight: 600; color: var(--ink-gray-6, #64748b); }
@media (max-width: 768px) {
	.dd-week-bars { gap: 5px; height: 150px; }
	.dd-week-bar-val { display: none; }
}

/* Full-year monthly trend bar chart */
.dd-week-label-btn {
	border: 0;
	background: transparent;
	cursor: pointer;
	font: inherit;
	color: var(--ds-accent, #2563eb);
	text-decoration: underline;
	text-underline-offset: 2px;
}
.dd-week-label-btn:hover { color: var(--ds-accent, #2563eb); }
.dd-week-row { cursor: pointer; }
.dd-table tr.dd-week-row:hover td { background: var(--surface-gray-2, #f8fbff); }
.dd-selected-row td { background: rgb(59 130 246 / 0.18) !important; }
.dd-week-bar-col { cursor: pointer; }
.dd-week-bar-selected .dd-week-bar-track i { background: linear-gradient(180deg, #60a5fa, #1d4ed8); box-shadow: 0 0 0 2px #93c5fd; }
.dd-cal-clickable { cursor: pointer; }
.dd-cal-clickable:hover { outline: 1.5px solid #93c5fd; outline-offset: -1.5px; }
.dd-cal-selected { outline: 2px solid #2563eb; outline-offset: -2px; font-weight: 800; }

.dd-year-chart { padding: 1.25rem; }
.dd-year-bars {
	display: grid;
	grid-template-columns: repeat(12, minmax(0, 1fr));
	gap: 8px;
	align-items: end;
	height: 250px;
	margin-top: 1rem;
	padding-bottom: 4px;
	background-image: repeating-linear-gradient(
		to top,
		transparent 0,
		transparent 49px,
		#eff6ff 49px,
		#eff6ff 50px
	);
}
.dd-year-col {
	display: flex;
	flex-direction: column;
	align-items: center;
	height: 100%;
	gap: 6px;
	min-width: 0;
}
.dd-year-val {
	font-size: 9px;
	color: var(--ds-accent, #2563eb);
	white-space: nowrap;
	min-height: 12px;
	font-variant-numeric: tabular-nums;
}
.dd-year-track {
	flex: 1;
	width: 100%;
	max-width: 42px;
	display: flex;
	align-items: flex-end;
	border-radius: 8px 8px 0 0;
	background: rgb(59 130 246 / 0.10);
	overflow: hidden;
}
.dd-year-track i {
	display: block;
	width: 100%;
	min-height: 3px;
	border-radius: 8px 8px 0 0;
	background: linear-gradient(180deg, #38bdf8, #2563eb);
	transition: height 250ms ease;
}
.dd-year-col:hover .dd-year-track i { background: linear-gradient(180deg, #60a5fa, #1d4ed8); }
.dd-year-col > span { font-size: 10px; font-weight: 600; color: var(--ink-gray-6, #64748b); }
@media (max-width: 768px) {
	.dd-year-bars { gap: 4px; height: 190px; }
	.dd-year-val { display: none; }
	.dd-year-col > span { font-size: 8px; }
}

/* Dark mode: status chips, flags and calendar cell tints */
[data-theme="dark"] .st-present, [data-theme="dark"] .dd-cell-st-present { background: rgb(16 185 129 / 0.18); color: #6ee7b7; }
[data-theme="dark"] .st-half, [data-theme="dark"] .dd-cell-st-half,
[data-theme="dark"] .dd-flag-late { background: rgb(245 158 11 / 0.18); color: #fcd34d; }
[data-theme="dark"] .st-leave, [data-theme="dark"] .dd-cell-st-leave { background: rgb(59 130 246 / 0.18); color: #93c5fd; }
[data-theme="dark"] .st-absent, [data-theme="dark"] .dd-cell-st-absent { background: rgb(239 68 68 / 0.18); color: #fca5a5; }
[data-theme="dark"] .st-none, [data-theme="dark"] .dd-cell-st-none { background: rgb(100 116 139 / 0.22); color: #94a3b8; }
[data-theme="dark"] .dd-flag-early { background: rgb(139 92 246 / 0.18); color: #c4b5fd; }

</style>
