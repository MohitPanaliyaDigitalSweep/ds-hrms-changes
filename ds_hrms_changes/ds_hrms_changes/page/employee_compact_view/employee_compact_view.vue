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
					<div class="dsd-avatar dsd-hero-avatar" :title="drone.profile?.employee_name">
						<img v-if="drone.profile?.image" :src="drone.profile.image" :alt="drone.profile?.employee_name" />
						<span v-else>{{ initials(drone.profile?.employee_name) }}</span>
					</div>
					<span
						class="dsd-hero-online"
						:class="drone.profile?.status === 'Active' ? 'is-active' : ''"
					></span>
				</div>
				<div class="dsd-hero-info">
					<div class="dsd-hero-eyebrow">EMPLOYEE SNAPSHOT</div>
					<div class="dsd-hero-name-row">
						<h2
							class="dsd-hero-name"
							style="cursor: pointer"
							title="Open Employee"
							@click="openDoc('Employee', drone.profile?.name)"
						>
							{{ drone.profile?.employee_name }}
						</h2>
						<span
							class="dsd-badge"
							:class="drone.profile?.status === 'Active' ? 'dsd-badge-green' : 'dsd-badge-gray'"
						>
							{{ drone.profile?.status }}
						</span>
					</div>
					<div class="dsd-hero-role">
						{{ drone.profile?.designation || "—" }}
						<span v-if="drone.profile?.department">· {{ drone.profile.department }}</span>
					</div>
					<div class="dsd-hero-chips">
						<span class="dsd-chip">{{ drone.profile?.name }}</span>
						<span v-if="drone.profile?.company" class="dsd-chip">{{ drone.profile.company }}</span>
						<span
							v-if="drone.profile?.cell_number"
							class="dsd-chip"
							style="cursor: pointer"
							title="Open Employee"
							@click="openDoc('Employee', drone.profile?.name)"
						>
							📱 {{ drone.profile.cell_number }}
						</span>
						<span v-if="drone.profile?.date_of_joining" class="dsd-chip">
							Joined {{ formatDate(drone.profile.date_of_joining) }}
						</span>
						<span class="dsd-chip dsd-chip-accent">{{ drone.year }} · {{ monthLabel }}</span>
					</div>
				</div>
			</section>

			<section class="dsd-spotlight">
				<component
					:is="stat.href ? 'a' : 'div'"
					v-for="stat in compactSpotlight"
					:key="stat.label"
					:href="stat.href"
					class="dsd-spot"
					:class="{ 'dsd-spot-clickable': stat.href || stat.action }"
					:title="stat.href || stat.action ? 'Click to view records' : ''"
					@click="!stat.href && stat.action && stat.action()"
				>
					<div class="dsd-spot-top">
						<span class="dsd-spot-icon" :style="{ background: stat.tint, color: stat.color }">{{ stat.mark }}</span>
						<span class="dsd-spot-label">{{ stat.label }}</span>
					</div>
					<div class="dsd-spot-value" :style="{ color: stat.color }">{{ stat.value }}</div>
					<div class="dsd-spot-hint">{{ stat.hint }}</div>
				</component>
			</section>

			<!-- Employee focus: drone view, compacted -->
			<section class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">
						Employee focus &middot; {{ drone.year }} &middot; {{ monthLabel }}
					</h2>
					<span class="dsd-section-sub">{{ drone.profile?.employee_name }} ({{ drone.profile?.name }})</span>
				</div>
				<div class="dsd-kpis">
					<component
						:is="k.href ? 'a' : 'div'"
						v-for="k in kpiCards"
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
				<div class="dsd-visual-grid">
					<div class="dsd-panel">
											<h3 class="dsd-panel-title">Monthly trend</h3>
											<svg class="dsd-line-chart" viewBox="0 0 300 150" preserveAspectRatio="none" aria-hidden="true">
												<line class="dsd-line-grid" x1="0" y1="37" x2="300" y2="37" />
												<line class="dsd-line-grid" x1="0" y1="75" x2="300" y2="75" />
												<line class="dsd-line-grid" x1="0" y1="112" x2="300" y2="112" />
												<polygon class="dsd-line-area" :points="trendAreaPoints" />
												<polyline class="dsd-line-present" :points="trendPresentPoints" />
												<polyline class="dsd-line-attendance" :points="trendRatePoints" />
												<circle v-for="(p, i) in trendPoints" :key="'p' + i" class="dsd-line-dot" stroke="#10b981" :cx="p.x" :cy="p.presentY" r="2.5" />
												<circle v-for="(p, i) in trendPoints" :key="'r' + i" class="dsd-line-dot" stroke="#3b82f6" :cx="p.x" :cy="p.rateY" r="2.5" />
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
										</div>
					<div class="dsd-panel">
											<h3 class="dsd-panel-title">Leave balance</h3>
											<div v-if="drone.leaves?.length" class="dsd-leaves">
												<div
													v-for="l in drone.leaves"
													:key="l.leave_type"
													class="dsd-mix-row clickable"
													title="View Leave Applications"
													@click="openList('Leave Application', { employee: drone.profile?.name, leave_type: l.leave_type })"
												>
													<div style="flex: 1">
														<div class="dsd-leave-top">
															<span>{{ l.leave_type }}</span><b>{{ l.balance }} / {{ l.allocated }}</b>
														</div>
														<div class="dsd-track">
															<i :style="{ width: Math.min(100, ((l.allocated - l.balance) / (l.allocated || 1)) * 100) + '%' }"></i>
														</div>
													</div>
												</div>
											</div>
											<div v-else class="dsd-empty">No leave allocation</div>
										</div>
				</div>
				<div class="dsd-visual-grid">
					<div class="dsd-panel">
											<h3 class="dsd-panel-title">Attendance split</h3>
											<div class="dsd-donut-row">
												<div class="dsd-donut" :style="{ background: donutStyle }">
													<div class="dsd-donut-hole">
														<b>{{ splitTotal }}</b><span>days</span>
													</div>
												</div>
												<div class="dsd-mix-legend">
													<div
														v-for="s in splitLegend"
														:key="s.label"
														class="dsd-mix-row"
														:class="{ clickable: s.action }"
														:title="s.action ? 'Click to view records' : ''"
														@click="s.action && s.action()"
													>
														<i :style="{ background: s.color }"></i>
														<span>{{ s.label }}</span>
														<span style="color: var(--ink-gray-6, #6b7280)">{{ s.pct }}%</span>
														<b>{{ s.value }}</b>
													</div>
												</div>
											</div>
										</div>
					<div class="dsd-panel" style="grid-column: 1 / -1">
						<h3 class="dsd-panel-title">Attendance calendar · {{ drone.year }} · {{ monthLabel }}</h3>
						<div class="dsd-legend" style="margin-bottom: 0.75rem">
							<span v-for="item in legend" :key="item.label" class="dsd-legend-item">
								<i :class="['dsd-swatch', item.class]"></i>{{ item.label }}
							</span>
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
										@click="cell.name && openDoc(cell.doctype, cell.name)"
									>
										<span v-if="cell.day">{{ cell.day }}</span>
										<span v-if="cell.late" class="dsd-dot dsd-dot-late"></span>
										<span v-if="cell.early" class="dsd-dot dsd-dot-early"></span>
									</div>
								</div>
							</div>
						</div>
					</div>
				</div>
			</section>

			<!-- All employees dashboard, compacted -->
			<section class="dsd-section" v-if="allEmployees">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">All employees &middot; {{ allEmployees.date }}</h2>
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
						<div
							v-for="s in allDistribution"
							:key="s.label"
							class="dsd-dist-row"
							:class="{ clickable: s.action }"
							:title="s.action ? 'Click to view records' : ''"
							style="cursor: pointer"
							@click="s.action && s.action()"
						>
							<span class="dsd-dist-label">{{ s.label }}</span>
							<div class="dsd-dist-track"><i :style="{ width: s.pct + '%', background: s.color }"></i></div>
							<b>{{ s.value }}</b>
						</div>
					</div>
				</div>
			</section>

			<!-- Daily attendance dashboard, compacted -->
			<section class="dsd-section" v-if="daily">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Daily attendance &middot; {{ daily.date }}</h2>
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
						<span
							v-for="s in daily.shifts"
							:key="s.name"
							class="dsd-badge dsd-badge-blue"
							style="cursor: pointer; padding: 3px 10px"
							:title="'View shift assignments'"
							@click="openList('Shift Assignment', { shift_type: s.name })"
						>
							{{ s.name }}
						</span>
					</div>
				</div>
			</section>

			<div class="dsd-links">
				<a :href="'/desk/performance/employee-drone-view'">Full Drone View</a>
				<a :href="'/desk/performance/daily-attendance-dashboard'">Daily Attendance</a>
				<a :href="'/desk/performance/all-employees-dashboard'">All Employees</a>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { Button, LoadingIndicator, Select } from "frappe-ui";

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
	return `dsd-s-${String(status || "none").toLowerCase().replace(/\s+/g, "-")}`;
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

const todayStr = () => new Date().toISOString().slice(0, 10);

const contactDetails = computed(() => {
	const p = drone.value?.profile || {};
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
	const p = drone.value?.profile || {};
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
	const p = drone.value?.profile || {};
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
	const p = drone.value?.profile || {};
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

const compactSpotlight = computed(() => {
	const k = drone.value?.kpis || {};
	const emp = drone.value?.profile?.name;
	const att = (status) => () => openList("Attendance", { employee: emp, status });
	const attHref = (status) => listUrl("Attendance", { employee: emp, status });
	return [
		{ label: "Attendance", value: `${k.attendance_rate ?? 0}%`, hint: "of working days", mark: "✓", color: "#047857", tint: "#d1fae5", action: att("Present"), href: attHref("Present") },
		{ label: "Present days", value: k.present ?? 0, hint: `${k.late_entries ?? 0} late entries`, mark: "◉", color: "#0f766e", tint: "#ccfbf1", action: att("Present"), href: attHref("Present") },
		{ label: "Hours logged", value: k.total_hours ?? 0, hint: `avg ${k.avg_hours ?? 0}h / day`, mark: "◷", color: "#1d4ed8", tint: "#dbeafe", action: att("Present"), href: attHref("Present") },
		{ label: "Leave balance", value: (drone.value?.leaves || []).reduce((sum, l) => sum + (l.balance || 0), 0), hint: "days remaining", mark: "✈", color: "#7c3aed", tint: "#ede9fe", action: () => openList("Leave Application", { employee: emp }), href: listUrl("Leave Application", { employee: emp }) },
		{ label: "On leave", value: k.on_leave ?? 0, hint: `${k.absent ?? 0} absent`, mark: "◔", color: "#b45309", tint: "#fef3c7", action: () => openList("Leave Application", { employee: emp }), href: listUrl("Leave Application", { employee: emp }) },
		{ label: "Overtime", value: drone.value?.overtime?.overall_score ?? 0, hint: `${drone.value?.overtime?.total_minutes ?? 0} minutes`, mark: "＋", color: "#be123c", tint: "#ffe4e6", action: () => openList("Overtime Request", { employee: emp }), href: listUrl("Overtime Request", { employee: emp }) },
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
	const emp = drone.value?.profile?.name;
	const att = (status) => () => openList("Attendance", { employee: emp, status });
	const attHref = (status) => listUrl("Attendance", { employee: emp, status });
	return [
		{ label: "Present", value: k.present, color: "#0f9d58", action: att("Present"), href: attHref("Present") },
		{ label: "Half day", value: k.half_day, color: "#b7791f", action: att("Half Day"), href: attHref("Half Day") },
		{ label: "Absent", value: k.absent, color: "#dc2626", action: att("Absent"), href: attHref("Absent") },
		{ label: "On leave", value: k.on_leave, color: "#2563eb", action: () => openList("Leave Application", { employee: emp }), href: listUrl("Leave Application", { employee: emp }) },
		{ label: "Late", value: k.late_entries, color: "#b45309", action: () => openList("Employee Checkin", { employee: emp, log_type: "IN" }), href: listUrl("Employee Checkin", { employee: emp, log_type: "IN" }) },
		{ label: "Early", value: k.early_exits, color: "#7c3aed", action: () => openList("Employee Checkin", { employee: emp, log_type: "OUT" }), href: listUrl("Employee Checkin", { employee: emp, log_type: "OUT" }) },
		{ label: "Hours", value: k.total_hours, color: "#0f766e", action: att("Present"), href: attHref("Present") },
		{ label: "Attendance %", value: `${k.attendance_rate || 0}%`, color: "#1d4ed8", action: att("Present"), href: attHref("Present") },
	];
});

const splitLegend = computed(() => {
	const counts = {};
	Object.values(drone.value?.month_events || {}).forEach((ev) => {
		counts[ev.status] = (counts[ev.status] || 0) + 1;
	});
	const emp = drone.value?.profile?.name;
	const total = Math.max(1, Object.values(counts).reduce((s, v) => s + v, 0));
	return Object.entries(counts)
		.sort((a, b) => b[1] - a[1])
		.map(([label, value]) => ({
			label,
			value,
			pct: Math.round((value / total) * 100),
			color: statusColors[label] || fallbackColor,
			action:
				label === "On Leave"
					? () => openList("Leave Application", { employee: emp })
					: label === "Holiday" || label === "Weekly Off"
						? null
						: () => openList("Attendance", { employee: emp, status: label }),
		}));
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
	Object.entries(drone.value?.events || {}).forEach(([dateStr, ev]) => {
		const index = Number(dateStr.slice(5, 7)) - 1;
		if (!buckets[index]) return;
		if (ev.status === "Present" || ev.status === "Work From Home") buckets[index].present++;
		else if (ev.status === "On Leave") buckets[index].leave++;
		else if (ev.status === "Half Day") buckets[index].half++;
		else if (ev.status === "Absent") buckets[index].absent++;
	});
	return buckets;
});

const trend = computed(() =>
	monthlyDetail.value.map((b) => ({
		...b,
		title: `${b.present} present · ${b.leave} on leave · ${b.half} half · ${b.absent} absent`,
	}))
);

const trendPoints = computed(() => {
	const maxPresent = Math.max(1, ...monthlyDetail.value.map((b) => b.present));
	return monthlyDetail.value.map((b, i) => {
		const x = (i / 11) * 290 + 5;
		const working = b.present + b.leave + b.half + b.absent;
		const rate = working ? (b.present / working) * 100 : 0;
		return { x, presentY: 135 - (b.present / maxPresent) * 120, rateY: 135 - (rate / 100) * 120 };
	});
});
const trendPresentPoints = computed(() => trendPoints.value.map((p) => `${p.x},${p.presentY}`).join(" "));
const trendRatePoints = computed(() => trendPoints.value.map((p) => `${p.x},${p.rateY}`).join(" "));
const trendAreaPoints = computed(() => `5,135 ${trendPresentPoints.value} 295,135`);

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

const legend = [
	{ label: "Present", class: statusClass("Present") },
	{ label: "Half Day", class: statusClass("Half Day") },
	{ label: "On Leave", class: statusClass("On Leave") },
	{ label: "Absent", class: statusClass("Absent") },
	{ label: "Holiday", class: statusClass("Holiday") },
	{ label: "Weekly Off", class: statusClass("Weekly Off") },
];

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

// Same 12-month calendar as Drone View (6 + 6), selected month highlighted.
const months = computed(() => {
	if (!drone.value) return [];
	const year = Number(selectedYear.value);
	const lang = window.frappe?.boot?.lang || "en";
	return Array.from({ length: 12 }, (_, monthIndex) => {
		const first = new Date(year, monthIndex, 1);
		const offset = (first.getDay() + 6) % 7;
		const total = new Date(year, monthIndex + 1, 0).getDate();
		const cells = [];
		for (let i = 0; i < offset; i++) cells.push({ empty: true, class: "dsd-s-none" });
		for (let day = 1; day <= total; day++) {
			const key = `${year}-${String(monthIndex + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
			const event = drone.value.events[key];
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
		{ label: "Late", value: k.late_entries, color: "#b45309", action: () => openList("Attendance", { attendance_date: date, late_entry: 1 }), href: listUrl("Attendance", { attendance_date: date, late_entry: 1 }) },
		{ label: "Early", value: k.early_exits, color: "#7c3aed", action: () => openList("Attendance", { attendance_date: date, early_exit: 1 }), href: listUrl("Attendance", { attendance_date: date, early_exit: 1 }) },
		{ label: "Half day", value: k.half_day, color: "#d97706", action: () => openList("Attendance", { attendance_date: date, status: "Half Day" }), href: listUrl("Attendance", { attendance_date: date, status: "Half Day" }) },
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
.ecv-header { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1rem; align-items: flex-end; margin-bottom: 1rem; }
.ecv-title { font-size: 20px; font-weight: 700; margin: 0; }
.ecv-subtitle { font-size: 12px; color: var(--text-muted, #6b7280); margin: 4px 0 0; }
.ecv-state { padding: 2rem; text-align: center; }
.ecv-error { color: #dc2626; }
@media (max-width: 768px) {
	.ecv { padding: 0.75rem; }
	.ecv .dsd-filters .dsd-select { width: 100% !important; }
	.ecv .dsd-filters .dsd-employee { width: 100% !important; }
}
</style>
