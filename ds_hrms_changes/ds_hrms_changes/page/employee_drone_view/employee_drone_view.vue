<template>
	<div class="drv">
		<header class="drv-header">
			<div>
				<h1 class="drv-title">Employee Drone View</h1>
				<p class="drv-subtitle">
					A complete picture of attendance, leave and work patterns
				</p>
			</div>
			<div class="dsd-filters">
				<label class="dsd-label" for="drv-employee">Employee</label>
				<select id="drv-employee" v-model="selectedEmployee" class="dsd-select dsd-employee">
					<option v-if="!employeeOptions.length" value="" disabled>Select an employee</option>
					<option v-for="opt in employeeOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<label class="dsd-label" for="drv-year">Year</label>
				<select id="drv-year" v-model="selectedYear" class="dsd-select">
					<option v-for="opt in yearOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<label class="dsd-label" for="drv-month">Month</label>
				<select id="drv-month" v-model="selectedMonth" class="dsd-select">
					<option v-for="opt in monthOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<button class="dsd-btn" :disabled="loading" @click="load">{{ loading ? "Refreshing…" : "Refresh" }}</button>
			</div>
		</header>

		<div v-if="loading && !data" class="drv-state dsd-spinner-wrap"><div class="dsd-spinner"></div><span>Loading…</span></div>
		<div v-else-if="error" class="drv-state drv-error">{{ error }}</div>

		<template v-else-if="data">
			<!-- Hero profile -->
			<section class="dsd-hero">
				<div class="dsd-hero-art" aria-hidden="true"></div>
				<div class="dsd-hero-avatar-wrap">
					<div class="dsd-avatar dsd-hero-avatar" :title="data.profile.employee_name">
						<img v-if="data.profile.image" :src="data.profile.image" :alt="data.profile.employee_name" />
						<span v-else>{{ initials(data.profile.employee_name) }}</span>
					</div>
					<span
						class="dsd-hero-online"
						:class="data.profile.status === 'Active' ? 'is-active' : ''"
						:title="data.profile.status"
					></span>
				</div>
				<div class="dsd-hero-info">
					<div class="dsd-hero-eyebrow">EMPLOYEE SNAPSHOT</div>
					<div class="dsd-hero-name-row">
						<h2
							class="dsd-hero-name"
							style="cursor: pointer"
							title="Open Employee"
							@click="openDoc('Employee', data.profile.name)"
						>
							{{ data.profile.employee_name }}
						</h2>
						<span
							class="dsd-badge"
							:class="data.profile.status === 'Active' ? 'dsd-badge-green' : 'dsd-badge-gray'"
						>
							{{ data.profile.status }}
						</span>
					</div>
					<div class="dsd-hero-role">
						{{ data.profile.designation || "—" }}
						<span v-if="data.profile.department">· {{ data.profile.department }}</span>
					</div>
					<div class="dsd-hero-chips">
						<span class="dsd-chip">{{ data.profile.name }}</span>
						<span v-if="data.profile.company" class="dsd-chip">
							{{ data.profile.company }}
						</span>
						<span v-if="data.profile.branch" class="dsd-chip">
							{{ data.profile.branch }}
						</span>
						<span
							v-if="data.profile.cell_number"
							class="dsd-chip"
							style="cursor: pointer"
							title="Open Employee"
							@click="openDoc('Employee', data.profile.name)"
						>
							{{ data.profile.cell_number }}
						</span>
						<span v-if="data.profile.date_of_joining" class="dsd-chip">
							Joined {{ formatDate(data.profile.date_of_joining) }}
						</span>
						<span v-if="tenure" class="dsd-chip dsd-chip-accent">{{ tenure }}</span>
						<span v-if="data.profile.reports_to" class="dsd-chip">
							Reports to {{ data.profile.reports_to }}
						</span>
					</div>
				</div>
			</section>

			<!-- Employee details -->
			<section class="dsd-detail-grid">
				<div class="dsd-detail-group">
					<h4 class="dsd-detail-title">Contact & Personal</h4>
					<div
						v-for="row in contactDetails"
						:key="row.label"
						class="dsd-detail-row"
						:class="{ clickable: !!row.action }"
						:title="row.action ? 'Click to view' : ''"
						@click="row.action && row.action()"
					>
						<span class="dsd-detail-label">{{ row.label }}</span>
						<span class="dsd-detail-value">{{ row.value }}</span>
					</div>
				</div>
				<div class="dsd-detail-group">
					<h4 class="dsd-detail-title">Employment</h4>
					<div
						v-for="row in employmentDetails"
						:key="row.label"
						class="dsd-detail-row"
						:class="{ clickable: !!row.action }"
						:title="row.action ? 'Click to view' : ''"
						@click="row.action && row.action()"
					>
						<span class="dsd-detail-label">{{ row.label }}</span>
						<span class="dsd-detail-value">{{ row.value }}</span>
					</div>
					<div class="dsd-detail-row">
						<span class="dsd-detail-label">Documents</span>
						<span
							class="dsd-detail-value clickable"
							style="cursor: pointer"
							title="Open employee documents"
							@click="openDoc('Employee', data.profile.name)"
						>
							{{ documentSummary.present }} / {{ documentSummary.required }} attached
						</span>
					</div>
				</div>
				<div class="dsd-detail-group">
					<h4 class="dsd-detail-title">Family Background</h4>
					<div
						v-for="row in familyDetails"
						:key="row.label"
						class="dsd-detail-row"
						:class="{ clickable: !!row.action }"
						:title="row.action ? 'Click to view' : ''"
						@click="row.action && row.action()"
					>
						<span class="dsd-detail-label">{{ row.label }}</span>
						<span class="dsd-detail-value">{{ row.value }}</span>
					</div>
				</div>
				<div class="dsd-detail-group">
					<h4 class="dsd-detail-title">Documents</h4>
					<div v-if="documentRows.length">
						<div
							v-for="row in documentRows"
							:key="row.name"
							class="dsd-doc-row"
							:title="row.status === 'Missing' ? 'Missing — open employee to add' : 'Open employee documents'"
							@click="openDoc('Employee', data.profile.name)"
						>
							<i style="width: 8px; height: 8px; border-radius: 50%; display: inline-block" :style="{ background: row.color }"></i>
							<span class="dsd-doc-name">{{ row.name }}</span>
							<span class="dsd-badge" :class="row.badgeClass">{{ row.badge }}</span>
						</div>
					</div>
					<div v-else class="dsd-empty">No document types configured.</div>
				</div>
			</section>

			<!-- Headline statistics -->
			<section class="dsd-spotlight">
				<component
					:is="stat.href ? 'a' : 'div'"
					v-for="stat in spotlight"
					:key="stat.label"
					:href="stat.href"
					class="dsd-spot"
					:class="{ 'dsd-spot-clickable': stat.href || stat.action }"
					:title="stat.href || stat.action ? 'Click to view records' : ''"
					@click="!stat.href && stat.action && stat.action()"
				>
					<div class="dsd-spot-top">
						<span class="dsd-spot-icon" :style="{ background: stat.tint, color: stat.color }">
							{{ stat.mark }}
						</span>
						<span class="dsd-spot-label">{{ stat.label }}</span>
					</div>
					<div class="dsd-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="dsd-spot-hint">{{ stat.hint }}</div>
				</component>
			</section>

			<!-- Visual analytics -->
			<div class="dsd-visual-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Attendance mix · {{ monthLabel }}</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: donutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ mixTotal }}</b><span>days</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<component
								:is="part.href ? 'a' : 'div'"
								v-for="part in attendanceMix"
								:key="part.label"
								:href="part.href"
								class="dsd-mix-row"
								:class="{ clickable: part.href || part.action }"
								:title="part.href || part.action ? 'Click to view records' : ''"
								@click="!part.href && part.action && part.action()"
							>
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span>
								<span style="color: var(--ink-gray-6, #6b7280)">{{ part.pct }}%</span>
								<b>{{ part.value }}</b>
							</component>
						</div>
					</div>
				</section>

				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Monthly activity · {{ data.year }}</h3>
					<svg class="dsd-line-chart" viewBox="0 0 300 150" preserveAspectRatio="none" aria-hidden="true">
						<line class="dsd-line-grid" x1="0" y1="37" x2="300" y2="37" />
						<line class="dsd-line-grid" x1="0" y1="75" x2="300" y2="75" />
						<line class="dsd-line-grid" x1="0" y1="112" x2="300" y2="112" />
						<polygon class="dsd-line-area" :points="trendAreaPoints" />
						<polyline class="dsd-line-present" :points="trendPresentPoints" />
						<polyline class="dsd-line-attendance" :points="trendRatePoints" />
						<circle
							v-for="(p, i) in trendPoints"
							:key="'p' + i"
							class="dsd-line-dot"
							stroke="#10b981"
							:cx="p.x"
							:cy="p.presentY"
							r="2.5"
						/>
						<circle
							v-for="(p, i) in trendPoints"
							:key="'r' + i"
							class="dsd-line-dot"
							stroke="#3b82f6"
							:cx="p.x"
							:cy="p.rateY"
							r="2.5"
						/>
					</svg>
					<div class="dsd-trend-labels">
						<span v-for="m in trend" :key="m.label" :title="m.title + ' — click for month'" style="cursor: pointer" @click="selectedMonth = String(m.month)">{{ m.short }}</span>
					</div>
					<div class="dsd-trend-legend">
						<span><i class="dsd-bar-present"></i>Present days</span>
						<span><i class="dsd-bar-leave"></i>Attendance %</span>
					</div>
					<div class="dsd-stack" style="margin-top: 0.75rem; height: 110px">
						<div
							v-for="m in monthlyStacks"
							:key="m.label"
							class="dsd-stack-col"
							:title="m.title + ' — click for month'"
							@click="selectedMonth = String(m.month)"
						>
							<div class="dsd-stack-bars">
								<i class="dsd-seg-present" :style="{ height: m.presentPct + '%' }"></i>
								<i class="dsd-seg-leave" :style="{ height: m.leavePct + '%' }"></i>
								<i class="dsd-seg-half" :style="{ height: m.halfPct + '%' }"></i>
								<i class="dsd-seg-absent" :style="{ height: m.absentPct + '%' }"></i>
							</div>
							<span>{{ m.short }}</span>
						</div>
					</div>
					<div class="dsd-trend-legend">
						<span><i class="dsd-seg-present"></i>Present</span>
						<span><i class="dsd-seg-leave"></i>On leave</span>
						<span><i class="dsd-seg-half"></i>Half day</span>
						<span><i class="dsd-seg-absent"></i>Absent</span>
					</div>
				</section>

				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Leave balance</h3>
					<div v-if="data.leaves.length" class="dsd-leaves">
						<div
							v-for="leave in data.leaves"
							:key="leave.leave_type"
							class="dsd-mix-row clickable"
							:title="'View Leave Applications'"
							@click="openList('Leave Application', { employee: data.profile.name, leave_type: leave.leave_type })"
						>
							<div style="flex: 1">
								<div class="dsd-leave-top">
									<span>{{ leave.leave_type }}</span>
									<span class="dsd-leave-balance">{{ leave.balance }}</span>
								</div>
								<div class="dsd-leave-caption">
									days left · {{ leave.taken }}/{{ leave.allocated }} used
								</div>
								<div class="dsd-track">
									<i :style="{ width: leavePercent(leave) + '%' }"></i>
								</div>
							</div>
						</div>
					</div>
					<div v-else class="dsd-empty">No leave allocation found.</div>
				</section>
			</div>

			<!-- Requests and overtime -->
			<div class="dsd-pair">
				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">Manual Attendance CheckIn Requests</h2>
						<button class="dsd-btn dsd-btn-solid" @click="newManualRequest">New Request</button>
					</div>
					<div class="dsd-panel">
						<div class="dsd-manual-top">
							<div>
								<div class="dsd-manual-value">
									{{ data.manual_requests?.remaining ?? 0 }}
									<span class="dsd-manual-limit"
										>/ {{ data.manual_requests?.limit ?? 0 }}</span
									>
								</div>
								<div class="dsd-leave-caption">
									requests left this month ·
									{{ data.manual_requests?.used ?? 0 }} used
								</div>
							</div>
							<div class="dsd-track" style="flex: 1; max-width: 180px">
								<i :style="{ width: manualUsedPercent + '%' }"></i>
							</div>
						</div>
						<div v-if="data.manual_requests?.recent?.length" class="dsd-manual-list">
							<div
								v-for="request in data.manual_requests.recent"
								:key="request.name"
								class="dsd-manual-item"
								@click="openDoc('Manual Attendance CheckIn Request', request.name)"
							>
								<span>{{ formatDate(request.date) }}</span>
								<span>{{ request.check_in }} – {{ request.check_out }}</span>
								<span class="dsd-badge dsd-badge-blue">{{ request.status }}</span>
								<span
									v-if="request.override_monthly_limit"
									class="dsd-manual-override"
								>
									HR override
								</span>
							</div>
						</div>
						<div v-else class="dsd-empty">No manual requests this month.</div>
					</div>
				</section>

				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">Overtime · this month</h2>
					</div>
					<div class="dsd-panel">
						<div class="dsd-overtime-top">
							<div>
								<div class="dsd-overtime-value">
									{{ data.overtime?.overall_score ?? 0 }}
								</div>
								<div class="dsd-leave-caption">
									overall score · {{ data.overtime?.total_minutes ?? 0 }} overtime
									minutes
								</div>
							</div>
							<div class="dsd-overtime-breakdown">
								<span
									class="clickable"
									title="View justified overtime"
									@click="openList('Overtime Request', { employee: data.profile.name, hr_decision: 'Justified' })"
								>
									Justified: <b>{{ data.overtime?.justified_minutes ?? 0 }}m</b>
								</span>
								<span
									class="clickable"
									title="View partially justified overtime"
									@click="openList('Overtime Request', { employee: data.profile.name, hr_decision: 'Partially Justified' })"
								>
									Partially:
									<b>{{ data.overtime?.partially_justified_minutes ?? 0 }}m</b>
								</span>
								<span
									class="clickable"
									title="View not justified overtime"
									@click="openList('Overtime Request', { employee: data.profile.name, hr_decision: 'Not Justified' })"
								>
									Not justified:
									<b>{{ data.overtime?.not_justified_minutes ?? 0 }}m</b>
								</span>
							</div>
						</div>
					</div>
				</section>
			</div>

			<!-- All statistics -->
			<section class="dsd-section">
				<h2 class="dsd-section-title">
					All statistics · {{ data.year }} · {{ monthLabel }}
				</h2>
				<div class="dsd-kpis">
					<component
						:is="kpi.href ? 'a' : 'div'"
						v-for="kpi in kpis"
						:key="kpi.label"
						:href="kpi.href"
						class="dsd-kpi"
						:class="{ 'dsd-kpi-clickable': kpi.href || kpi.action }"
						:title="kpi.href || kpi.action ? 'Click to view records' : ''"
						@click="!kpi.href && kpi.action && kpi.action()"
					>
						<div class="dsd-kpi-label">{{ kpi.label }}</div>
						<div class="dsd-kpi-value" :style="{ color: kpi.color }">
							{{ kpi.value }}
						</div>
						<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
					</component>
				</div>
			</section>

			<!-- Calendar -->
			<section class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">
						Attendance calendar · {{ data.year }} · {{ monthLabel }}
					</h2>
					<div class="dsd-legend">
						<span v-for="item in legend" :key="item.label" class="dsd-legend-item">
							<i :class="['dsd-swatch', item.class]"></i>{{ item.label }}
						</span>
					</div>
				</div>
				<div class="dsd-months">
					<div
						v-for="month in months"
						:key="month.label"
						class="dsd-panel dsd-month"
						:class="{ 'dsd-month-active': month.active }"
					>
						<h3
							class="dsd-month-name"
							:title="'Filter to ' + month.label"
							@click="selectedMonth = String(month.month)"
						>
							{{ month.label }}
						</h3>
						<div class="dsd-cal">
							<div v-for="(day, di) in weekdays" :key="di" class="dsd-cal-wd">{{ day }}</div>
							<div
								v-for="(cell, index) in month.cells"
								:key="index"
								:class="['dsd-day', cell.class, { clickable: cell.name }]"
								:title="cell.title"
								@click="openCell(cell)"
							>
								<span v-if="cell.day">{{ cell.day }}</span>
								<span v-if="cell.late" class="dsd-dot dsd-dot-late"></span>
								<span v-if="cell.early" class="dsd-dot dsd-dot-early"></span>
							</div>
						</div>
					</div>
				</div>
			</section>

			<!-- All employees (merged from Compact View) -->
			<section class="dsd-section" v-if="allEmployees">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">All employees · {{ allEmployees.date }}</h2>
					<span class="dsd-section-sub">{{ allEmployees.kpis?.total_employees }} employees</span>
				</div>
				<div class="dsd-kpis">
					<component
						:is="k.href ? 'a' : 'div'"
						v-for="k in allKpis"
						:key="k.label"
						:href="k.href"
						class="dsd-kpi"
						:class="{ 'dsd-kpi-clickable': k.href || k.action }"
						:title="k.href || k.action ? 'Click to view records' : ''"
						@click="!k.href && k.action && k.action()"
					>
						<div class="dsd-kpi-label">{{ k.label }}</div>
						<div class="dsd-kpi-value" :style="{ color: k.color }">{{ k.value }}</div>
					</component>
				</div>
				<div class="dsd-panel">
					<h3 class="dsd-panel-title">Today's status distribution</h3>
					<div>
						<component
							:is="s.href ? 'a' : 'div'"
							v-for="s in allDistribution"
							:key="s.label"
							:href="s.href"
							class="dsd-dist-row"
							:class="{ 'dsd-kpi-clickable': s.href || s.action }"
							:title="s.href || s.action ? 'Click to view records' : ''"
							style="cursor: pointer; text-decoration: none; color: inherit"
							@click="!s.href && s.action && s.action()"
						>
							<span class="dsd-dist-label">{{ s.label }}</span>
							<div class="dsd-dist-track"><i :style="{ width: s.pct + '%', background: s.color }"></i></div>
							<b>{{ s.value }}</b>
						</component>
					</div>
				</div>
			</section>

			<!-- Daily attendance (merged from Compact View) -->
			<section class="dsd-section" v-if="daily">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Daily attendance · {{ daily.date }}</h2>
					<span class="dsd-section-sub">{{ daily.kpis?.present }} present today</span>
				</div>
				<div class="dsd-kpis">
					<component
						:is="k.href ? 'a' : 'div'"
						v-for="k in dailyKpis"
						:key="k.label"
						:href="k.href"
						class="dsd-kpi"
						:class="{ 'dsd-kpi-clickable': k.href || k.action }"
						:title="k.href || k.action ? 'Click to view records' : ''"
						@click="!k.href && k.action && k.action()"
					>
						<div class="dsd-kpi-label">{{ k.label }}</div>
						<div class="dsd-kpi-value" :style="{ color: k.color }">{{ k.value }}</div>
					</component>
				</div>
				<div class="dsd-panel" v-if="daily.shifts?.length">
					<h3 class="dsd-panel-title">Shifts</h3>
					<div style="display: flex; flex-wrap: wrap; gap: 0.5rem">
						<a
							v-for="s in daily.shifts"
							:key="s.name"
							:href="listUrl('Shift Assignment', { shift_type: s.name })"
							class="dsd-badge dsd-badge-blue"
							style="cursor: pointer; padding: 3px 10px; text-decoration: none"
							title="View shift assignments"
						>
							{{ s.name }}
						</a>
					</div>
				</div>
			</section>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
// Custom-only report: no frappe-ui components.

const API = "ds_hrms_changes.api.employee_drone_view";
const DASH_API = "ds_hrms_changes.api.employee_dashboards";

const allEmployees = ref(null);
const daily = ref(null);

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
	return `dsd-s-${String(status || "none")
		.toLowerCase()
		.replace(/\s+/g, "-")}`;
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

function openList(doctype, filters) {
	if (!window.frappe) return;
	window.frappe.set_route("List", doctype, filters || {});
}

// URL for a filtered list, so cards/rows can be real hyperlinks.
function listUrl(doctype, filters) {
	const slug = String(doctype).toLowerCase().replace(/\s+/g, "-");
	const qs = Object.entries(filters || {})
		.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(typeof v === "object" ? JSON.stringify(v) : v)}`)
		.join("&");
	return `/desk/${slug}${qs ? "?" + qs : ""}`;
}

function openAttendanceList(status) {
	openList("Attendance", { employee: data.value?.profile?.name, status: status });
}

function openLeaveList() {
	openList("Leave Application", { employee: data.value?.profile?.name });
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
	const emp = data.value?.profile?.name;
	return [
		{
			label: "Present days",
			value: k.present ?? 0,
			hint: "including WFH",
			color: "#0f9d58",
			action: () => openAttendanceList("Present"), href: listUrl("Attendance", { employee: emp, status: "Present" }),
		},
		{
			label: "Half days",
			value: k.half_day ?? 0,
			hint: "marked for the period",
			color: "#b7791f",
			action: () => openAttendanceList("Half Day"), href: listUrl("Attendance", { employee: emp, status: "Half Day" }),
		},
		{
			label: "Absent days",
			value: k.absent ?? 0,
			hint: "marked for the period",
			color: "#dc2626",
			action: () => openAttendanceList("Absent"), href: listUrl("Attendance", { employee: emp, status: "Absent" }),
		},
		{
			label: "On leave",
			value: k.on_leave ?? 0,
			hint: "marked for the period",
			color: "#2563eb",
			action: openLeaveList,
		},
		{
			label: "Late entries",
			value: k.late_entries ?? 0,
			hint: "check-in punches",
			color: "#b45309",
			action: () => openList("Employee Checkin", { employee: emp, log_type: "IN" }), href: listUrl("Employee Checkin", { employee: emp, log_type: "IN" }),
		},
		{
			label: "Early exits",
			value: k.early_exits ?? 0,
			hint: "check-out punches",
			color: "#7c3aed",
			action: () => openList("Employee Checkin", { employee: emp, log_type: "OUT" }), href: listUrl("Employee Checkin", { employee: emp, log_type: "OUT" }),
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
			action: () => openList("Manual Attendance CheckIn Request", { employee: emp }), href: listUrl("Manual Attendance CheckIn Request", { employee: emp }),
		},
		{
			label: "Overtime score",
			value: data.value?.overtime?.overall_score ?? 0,
			hint: `${data.value?.overtime?.total_minutes ?? 0} minutes this month`,
			color: "#0f766e",
			action: () => openList("Overtime Request", { employee: emp }), href: listUrl("Overtime Request", { employee: emp }),
		},
	];
});

const spotlight = computed(() => {
	const k = data.value?.kpis || {};
	const leaves = data.value?.leaves || [];
	const emp = data.value?.profile?.name;
	return [
		{
			label: "Attendance",
			value: `${k.attendance_rate ?? 0}%`,
			hint: "of working days",
			mark: "✓",
			color: "#047857",
			tint: "#d1fae5",
			action: () => openAttendanceList("Present"), href: listUrl("Attendance", { employee: emp, status: "Present" }),
		},
		{
			label: "Present days",
			value: k.present ?? 0,
			hint: `${k.half_day ?? 0} half · ${k.absent ?? 0} absent`,
			mark: "◉",
			color: "#0f766e",
			tint: "#ccfbf1",
			action: () => openAttendanceList("Present"), href: listUrl("Attendance", { employee: emp, status: "Present" }),
		},
		{
			label: "Hours logged",
			value: k.total_hours ?? 0,
			hint: `avg ${k.avg_hours ?? 0}h / worked day`,
			mark: "◷",
			color: "#1d4ed8",
			tint: "#dbeafe",
			action: () => openAttendanceList("Present"), href: listUrl("Attendance", { employee: emp, status: "Present" }),
		},
		{
			label: "Leave balance",
			value: leaves.reduce((sum, l) => sum + (l.balance || 0), 0),
			hint: `${leaves.length} leave types`,
			mark: "✈",
			color: "#7c3aed",
			tint: "#ede9fe",
			action: openLeaveList,
		},
		{
			label: "Punctuality",
			value: k.late_entries ?? 0,
			hint: `${k.early_exits ?? 0} early exits`,
			mark: "◔",
			color: "#b45309",
			tint: "#fef3c7",
			action: () => openList("Employee Checkin", { employee: emp, log_type: "IN" }), href: listUrl("Employee Checkin", { employee: emp, log_type: "IN" }),
		},
		{
			label: "Overtime",
			value: data.value?.overtime?.overall_score ?? 0,
			hint: `${data.value?.overtime?.total_minutes ?? 0} minutes`,
			mark: "＋",
			color: "#be123c",
			tint: "#ffe4e6",
			action: () => openList("Overtime Request", { employee: emp }), href: listUrl("Overtime Request", { employee: emp }),
		},
	];
});

const attendanceMix = computed(() => {
	const counts = {};
	Object.values(data.value?.month_events || {}).forEach((event) => {
		counts[event.status] = (counts[event.status] || 0) + 1;
	});
	const total = Math.max(1, Object.values(counts).reduce((s, v) => s + v, 0));
	return Object.entries(counts)
		.sort((a, b) => b[1] - a[1])
		.map(([label, value]) => ({
			label,
			value,
			pct: Math.round((value / total) * 100),
			color: mixColors[label] || "#cbd5e1",
			action:
				label === "On Leave"
					? openLeaveList
					: label === "Holiday" || label === "Weekly Off"
						? null
						: () => openAttendanceList(label),
			href:
				label === "On Leave"
					? listUrl("Leave Application", { employee: data.value?.profile?.name })
					: label === "Holiday" || label === "Weekly Off"
						? null
						: listUrl("Attendance", { employee: data.value?.profile?.name, status: label }),
		}));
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
	return buckets.map((bucket, index) => ({
		...bucket,
		month: index + 1,
		present: (bucket.present / max) * 100,
		leave: (bucket.leave / max) * 100,
		absent: (bucket.absent / max) * 100,
		title: `Present ${Math.round(bucket.present)}% · Leave ${Math.round(
			bucket.leave
		)}% · Absent ${Math.round(bucket.absent)}%`,
	}));
});

function ageFrom(dob) {
	if (!dob) return "";
	const birth = new Date(String(dob).slice(0, 10));
	if (Number.isNaN(birth.getTime())) return "";
	const now = new Date();
	let years = now.getFullYear() - birth.getFullYear();
	const m = now.getMonth() - birth.getMonth();
	if (m < 0 || (m === 0 && now.getDate() < birth.getDate())) years -= 1;
	return `${years}y`;
}

const contactDetails = computed(() => {
	const p = data.value?.profile || {};
	const emp = p.name;
	return [
		{ label: "Mobile", value: p.cell_number || "—", action: () => openDoc("Employee", emp) },
		{ label: "Personal Email", value: p.personal_email || "—", action: () => openDoc("Employee", emp) },
		{ label: "Company Email", value: p.company_email || "—", action: () => openDoc("Employee", emp) },
		{ label: "Date of Birth", value: p.date_of_birth ? `${formatDate(p.date_of_birth)} (${ageFrom(p.date_of_birth)})` : "—" },
		{ label: "Gender", value: p.gender || "—" },
		{ label: "Marital Status", value: p.marital_status || "—", action: () => openDoc("Employee", emp) },
		{ label: "Blood Group", value: p.blood_group || "—", action: () => openDoc("Employee", emp) },
	];
});

const employmentDetails = computed(() => {
	const p = data.value?.profile || {};
	const emp = p.name;
	return [
		{ label: "Employment Type", value: p.employment_type || "—", action: () => openDoc("Employee", emp) },
		{ label: "Default Shift", value: p.default_shift || "—", action: p.default_shift ? () => openDoc("Shift Type", p.default_shift) : null },
		{ label: "Joined", value: p.date_of_joining ? formatDate(p.date_of_joining) : "—", action: () => openDoc("Employee", emp) },
		{ label: "Relieving Date", value: p.relieving_date ? formatDate(p.relieving_date) : "—", action: () => openDoc("Employee", emp) },
		{ label: "Contract Ends", value: p.contract_end_date ? formatDate(p.contract_end_date) : "—", action: () => openDoc("Employee", emp) },
		{ label: "Reports To", value: p.reports_to || "—", action: p.reports_to ? () => openDoc("Employee", p.reports_to) : null },
		{ label: "Department", value: p.department || "—", action: () => openList("Employee", { department: p.department }) },
	];
});

const familyDetails = computed(() => {
	const p = data.value?.profile || {};
	const emp = p.name;
	return [
		{ label: "Father", value: p.father_name || "—", action: () => openDoc("Employee", emp) },
		{ label: "Father Occupation", value: p.father_occupation || "—", action: () => openDoc("Employee", emp) },
		{ label: "Mother", value: p.mother_name || "—", action: () => openDoc("Employee", emp) },
		{ label: "Mother Occupation", value: p.mother_occupation || "—", action: () => openDoc("Employee", emp) },
		{ label: "Spouse", value: p.spouse_name || "—", action: () => openDoc("Employee", emp) },
		{ label: "Spouse DOB", value: p.spouse_date_of_birth ? formatDate(p.spouse_date_of_birth) : "—", action: () => openDoc("Employee", emp) },
		{ label: "Anniversary", value: p.marriage_anniversary_date ? formatDate(p.marriage_anniversary_date) : "—", action: () => openDoc("Employee", emp) },
		{ label: "Children", value: p.number_of_children ?? "—", action: () => openDoc("Employee", emp) },
	];
});

const documentRows = computed(() => {
	const p = data.value?.profile || {};
	const given = new Map((p.documents || []).map((d) => [d.document_type, d]));
	return (p.required_documents || []).map((name) => {
		const row = given.get(name);
		const attached = !!(row && row.has_attachment);
		return {
			name,
			status: attached ? row.status || "Submitted" : "Missing",
			badge: attached ? row.status || "Submitted" : "Missing",
			badgeClass: attached ? "dsd-badge-green" : "dsd-badge-gray",
			color: attached ? "#10b981" : "#ef4444",
		};
	});
});

const documentSummary = computed(() => ({
	present: documentRows.value.filter((r) => r.badge !== "Missing").length,
	required: documentRows.value.length,
}));

const monthlyDetail = computed(() => {
	const buckets = Array.from({ length: 12 }, (_, i) => {
		const first = new Date(2000, i, 1);
		return {
			month: i + 1,
			label: first.toLocaleDateString("en", { month: "long" }),
			short: first.toLocaleDateString("en", { month: "short" }),
			present: 0,
			leave: 0,
			half: 0,
			absent: 0,
		};
	});
	Object.entries(data.value?.events || {}).forEach(([dateStr, event]) => {
		const index = Number(dateStr.slice(5, 7)) - 1;
		if (!buckets[index]) return;
		if (event.status === "Present" || event.status === "Work From Home") buckets[index].present++;
		else if (event.status === "On Leave") buckets[index].leave++;
		else if (event.status === "Half Day") buckets[index].half++;
		else if (event.status === "Absent") buckets[index].absent++;
	});
	return buckets;
});

const trendPoints = computed(() => {
	const maxPresent = Math.max(1, ...monthlyDetail.value.map((b) => b.present));
	return monthlyDetail.value.map((b, i) => {
		const x = (i / 11) * 290 + 5;
		const working = b.present + b.leave + b.half + b.absent;
		const rate = working ? (b.present / working) * 100 : 0;
		return {
			x,
			presentY: 135 - (b.present / maxPresent) * 120,
			rateY: 135 - (rate / 100) * 120,
			rate,
		};
	});
});
const trendPresentPoints = computed(() => trendPoints.value.map((p) => `${p.x},${p.presentY}`).join(" "));
const trendRatePoints = computed(() => trendPoints.value.map((p) => `${p.x},${p.rateY}`).join(" "));
const trendAreaPoints = computed(
	() => `5,135 ${trendPresentPoints.value} 295,135`
);

const monthlyStacks = computed(() =>
	monthlyDetail.value.map((b) => {
		const total = Math.max(1, b.present + b.leave + b.half + b.absent);
		const pct = (v) => Math.round((v / total) * 100);
		return {
			...b,
			presentPct: pct(b.present),
			leavePct: pct(b.leave),
			halfPct: pct(b.half),
			absentPct: pct(b.absent),
			title: `${b.present} present · ${b.leave} on leave · ${b.half} half day · ${b.absent} absent`,
		};
	})
);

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

const allKpis = computed(() => {
	const k = allEmployees.value?.kpis || {};
	const date = allEmployees.value?.date;
	return [
		{ label: "Total", value: k.total_employees, color: "#1f2937", action: () => openList("Employee", { status: "Active" }), href: listUrl("Employee", { status: "Active" }) },
		{ label: "Present", value: k.present, color: "#0f9d58", action: () => openList("Attendance", { attendance_date: date, status: "Present" }), href: listUrl("Attendance", { attendance_date: date, status: "Present" }) },
		{ label: "On leave", value: k.on_leave, color: "#2563eb", action: () => openList("Leave Application", { status: "Approved" }), href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Absent", value: k.absent, color: "#dc2626", action: () => openList("Attendance", { attendance_date: date, status: "Absent" }), href: listUrl("Attendance", { attendance_date: date, status: "Absent" }) },
		{ label: "Not marked", value: k.not_marked, color: "#9ca3af", action: () => openList("Attendance", { attendance_date: date }), href: listUrl("Attendance", { attendance_date: date }) },
		{ label: "Departments", value: k.departments, color: "#7c3aed", action: () => openList("Department", {}), href: listUrl("Department", {}) },
	];
});
const allDistribution = computed(() => {
	const k = allEmployees.value?.kpis || {};
	const date = allEmployees.value?.date;
	const total = k.total_employees || 1;
	return [
		{ label: "Present", value: k.present || 0, color: "#0f9d58", action: () => openList("Attendance", { attendance_date: date, status: "Present" }), href: listUrl("Attendance", { attendance_date: date, status: "Present" }) },
		{ label: "On leave", value: k.on_leave || 0, color: "#2563eb", action: () => openList("Leave Application", { status: "Approved" }), href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Absent", value: k.absent || 0, color: "#dc2626", action: () => openList("Attendance", { attendance_date: date, status: "Absent" }), href: listUrl("Attendance", { attendance_date: date, status: "Absent" }) },
		{ label: "Not marked", value: k.not_marked || 0, color: "#9ca3af", action: () => openList("Attendance", { attendance_date: date }), href: listUrl("Attendance", { attendance_date: date }) },
	].map((s) => ({ ...s, pct: (s.value / total) * 100 }));
});

const dailyKpis = computed(() => {
	const k = daily.value?.kpis || {};
	const date = daily.value?.date;
	return [
		{ label: "Present", value: k.present, color: "#0f9d58", action: () => openList("Attendance", { attendance_date: date, status: "Present" }), href: listUrl("Attendance", { attendance_date: date, status: "Present" }) },
		{ label: "On leave", value: k.on_leave, color: "#2563eb", action: () => openList("Leave Application", { status: "Approved" }), href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Absent", value: k.absent, color: "#dc2626", action: () => openList("Attendance", { attendance_date: date, status: "Absent" }), href: listUrl("Attendance", { attendance_date: date, status: "Absent" }) },
		{ label: "Late", value: k.late_entries, color: "#b45309", action: () => openList("Employee Checkin", { log_type: "IN" }), href: listUrl("Employee Checkin", { log_type: "IN" }) },
		{ label: "Early", value: k.early_exits, color: "#7c3aed", action: () => openList("Employee Checkin", { log_type: "OUT" }), href: listUrl("Employee Checkin", { log_type: "OUT" }) },
		{ label: "Half day", value: k.half_day, color: "#d97706", action: () => openList("Attendance", { attendance_date: date, status: "Half Day" }), href: listUrl("Attendance", { attendance_date: date, status: "Half Day" }) },
	];
});

async function load() {
	if (!selectedEmployee.value || !selectedYear.value) return;
	loading.value = true;
	error.value = "";
	try {
		const [droneData, allData, dailyData] = await Promise.all([
			window.frappe.xcall(`${API}.get_drone_view`, {
				employee: selectedEmployee.value,
				year: Number(selectedYear.value),
				month: Number(selectedMonth.value),
			}),
			window.frappe.xcall(`${DASH_API}.get_all_employees_dashboard`).catch(() => null),
			window.frappe.xcall(`${DASH_API}.get_daily_dashboard`).catch(() => null),
		]);
		data.value = droneData;
		allEmployees.value = allData;
		daily.value = dailyData;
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

<style src="../dashboard-ui.css"></style>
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
.drv-title { font-size: 20px; font-weight: 700; margin: 0; }
.drv-subtitle { margin: 4px 0 0; color: var(--ink-gray-6, #6b7280); }
.drv-state { padding: 3rem; text-align: center; }
.drv-error { color: #b91c1c; }
@media (max-width: 768px) {
	.drv { padding: 0.75rem; }
	.drv-header { margin: -0.75rem 0 0.75rem; padding-top: 0.75rem; }
	.dsd-filters .dsd-select { width: 100% !important; }
	.dsd-pair { grid-template-columns: 1fr; }
	.dsd-kpis { grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); }
}
</style>
