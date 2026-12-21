<template>
	<div class="dd">
		<header class="dd-header">
			<div>
				<h1 class="dd-title">Daily Attendance</h1>
				<p class="dd-subtitle">
					One day across the workforce &middot; attendance, check-ins, leave and requests
				</p>
			</div>
			<div class="dsd-filters">
				<label class="dsd-label" for="dd-date">Date</label>
				<input id="dd-date" v-model="date" type="date" class="dsd-date" @change="load" />
				<button class="dsd-btn" :disabled="loading" @click="load">
					{{ loading ? "Refreshing…" : "Refresh" }}
				</button>
			</div>
		</header>

		<div v-if="loading && !data" class="dsd-spinner-wrap">
			<div class="dsd-spinner"></div>
			<span>Loading the day…</span>
		</div>
		<div v-else-if="error" class="dd-state dd-error">{{ error }}</div>

		<template v-else-if="data">
			<!-- Hero -->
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
			</section>

			<!-- Headline KPIs -->
			<section class="dsd-spotlight">
				<component
					:is="stat.href ? 'a' : 'div'"
					v-for="stat in dailySpotlight"
					:key="stat.label"
					:href="stat.href"
					class="dsd-spot dsd-spot-clickable"
					:title="stat.title || 'Click to view records'"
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

			<!-- Insights -->
			<div class="dd-visual-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">
						Today's status mix <span class="dsd-panel-hint">click a row to drill down</span>
					</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: dailyDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ dailyMixTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<a
								v-for="part in dailyMix"
								:key="part.label"
								:href="part.href"
								class="dsd-mix-row clickable"
								:title="'View ' + part.label"
							>
								<i :style="{ background: part.color }"></i>
								<span>{{ part.label }}</span>
								<span class="dsd-muted">{{ part.pct }}%</span>
								<b>{{ part.value }}</b>
							</a>
						</div>
					</div>
				</section>
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Leave outlook</h3>
					<div class="dsd-upcoming">
						<a class="dsd-upcoming-stat" :href="listUrl('Leave Application', { status: 'Approved' })" title="Approved leave applications">
							<span>On leave today</span><b>{{ data.kpis?.on_leave ?? 0 }}</b>
						</a>
						<a class="dsd-upcoming-stat" :href="listUrl('Leave Application', { status: 'Approved' })" title="Approved leave in the next 7 days">
							<span>Next 7 days</span><b>{{ data.kpis?.on_leave_next_week ?? 0 }}</b>
						</a>
						<a class="dsd-upcoming-stat" :href="listUrl('Manual Attendance CheckIn Request', { docstatus: 0 })" title="Pending manual requests">
							<span>Pending requests</span><b>{{ data.kpis?.pending_requests ?? 0 }}</b>
						</a>
					</div>
				</section>
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">Shifts in use</h3>
					<div v-if="shiftRows.length">
						<a
							v-for="s in shiftRows"
							:key="s.name"
							class="dsd-dist-row"
							:href="listUrl('Shift Assignment', { shift_type: s.name })"
							:title="'View ' + s.name + ' assignments'"
						>
							<span class="dsd-dist-label">{{ s.name }}</span>
							<div class="dsd-dist-track"><i :style="{ width: s.pct + '%', background: '#6366f1' }"></i></div>
							<b>{{ s.count }}</b>
						</a>
					</div>
					<div v-else class="dsd-empty">No shifts assigned today.</div>
					<div class="dsd-upcoming" style="margin-top: 0.75rem">
						<a class="dsd-upcoming-stat" :href="listUrl('Attendance', { attendance_date: data.date })" title="Attendance marked for the day">
							<span>Marked</span><b>{{ markedCount }}</b>
						</a>
						<a class="dsd-upcoming-stat" :href="listUrl('Employee Checkin', {})" title="Employee check-in logs">
							<span>Checked in</span><b>{{ checkedIn }}</b>
						</a>
						<a class="dsd-upcoming-stat" :href="listUrl('Attendance', { attendance_date: data.date })" title="Average worked hours from attendance">
							<span>Avg hours</span><b>{{ avgHours }}</b>
						</a>
					</div>
				</section>
			</div>

			<!-- Breakdown statistics with drill-down -->
			<section class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Attendance breakdown · {{ formatDate(data.date) }}</h2>
					<span class="dsd-section-sub">click a card to see the people behind it</span>
				</div>
				<div class="dsd-kpis">
					<div
						v-for="kpi in kpis"
						:key="kpi.key"
						class="dsd-kpi dsd-kpi-clickable"
						:title="'Show ' + kpi.label"
						@click="showDetail(kpi)"
					>
						<div class="dsd-kpi-label">{{ kpi.label }}</div>
						<div class="dsd-kpi-value" :style="{ color: kpi.color }">{{ kpi.value }}</div>
						<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
					</div>
				</div>
			</section>

			<section v-if="activeKpi" class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">{{ activeKpi.label }} · details</h2>
					<button class="dsd-btn dsd-btn-ghost" @click="activeKpi = null">Close</button>
				</div>
				<div class="dsd-panel dsd-table-wrap">
					<table class="dsd-table">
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
								class="dsd-row-clickable"
								:title="row.drone ? 'Open drone view' : 'Open record'"
								@click="openDetailRow(row)"
							>
								<td>
									{{ row.employee_name }}
									<span class="dsd-muted">{{ row.employee }}</span>
								</td>
								<td>{{ row.designation || "—" }}</td>
								<td>{{ row.department || "—" }}</td>
								<td>{{ row.status }}</td>
								<td>{{ row.detail || "—" }}</td>
							</tr>
							<tr v-if="!detailRows.length">
								<td colspan="5" class="dsd-muted">Nothing to show for this card.</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<!-- Pending manual attendance requests -->
			<section class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Pending manual attendance requests</h2>
					<span class="dsd-section-sub">{{ data.requests.length }} awaiting approval</span>
				</div>
				<div v-if="data.requests.length" class="dsd-panel dsd-table-wrap">
					<table class="dsd-table">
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
									<span class="dsd-link" @click="openDrone(request.employee)">{{ request.employee_name }}</span>
									<span class="dsd-muted">{{ request.employee }}</span>
								</td>
								<td>{{ formatDate(request.date) }}</td>
								<td>{{ request.check_in }}</td>
								<td>{{ request.check_out }}</td>
								<td>{{ request.reason }}</td>
								<td>
									<span v-if="request.override_monthly_limit" class="dsd-badge dsd-badge-purple">HR override</span>
									<span v-else class="dsd-muted">—</span>
								</td>
								<td class="dsd-actions">
									<button class="dsd-btn dsd-btn-solid" @click="action(request, 'approve')">Approve</button>
									<button class="dsd-btn" @click="action(request, 'reject')">Reject</button>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
				<div v-else class="dsd-panel dsd-empty">No requests awaiting approval.</div>
			</section>

			<!-- Leave lists -->
			<div class="dsd-pair">
				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">On leave today</h2>
						<span class="dsd-section-sub">{{ data.on_leave_today.length }}</span>
					</div>
					<div v-if="data.on_leave_today.length" class="dsd-panel dsd-table-wrap">
						<table class="dsd-table">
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
										<span class="dsd-muted">{{ leave.employee }}</span>
									</td>
									<td>{{ leave.leave_type || "—" }}</td>
									<td>{{ leave.source }}</td>
									<td>
										<span
											v-if="leave.leave_application"
											class="dsd-link"
											@click="openDoc('Leave Application', leave.leave_application)"
											>View request</span
										>
										<span v-else class="dsd-link" @click="openDrone(leave.employee)">Open drone view</span>
									</td>
								</tr>
							</tbody>
						</table>
					</div>
					<div v-else class="dsd-panel dsd-empty">No one is on leave today.</div>
				</section>

				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">On leave next 7 days</h2>
						<span class="dsd-section-sub">{{ data.on_leave_next_week.length }}</span>
					</div>
					<div v-if="data.on_leave_next_week.length" class="dsd-panel dsd-table-wrap">
						<table class="dsd-table">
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
									class="dsd-row-clickable"
									@click="openDoc('Leave Application', leave.name)"
								>
									<td>
										{{ leave.employee_name }}
										<span class="dsd-muted">{{ leave.employee }}</span>
									</td>
									<td>{{ leave.leave_type }}</td>
									<td>{{ formatDate(leave.from_date) }}</td>
									<td>{{ formatDate(leave.to_date) }}</td>
									<td>{{ leave.total_leave_days }}</td>
								</tr>
							</tbody>
						</table>
					</div>
					<div v-else class="dsd-panel dsd-empty">No approved leave in the next 7 days.</div>
				</section>
			</div>

			<!-- Employee-wise attendance -->
			<section class="dsd-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Employee-wise attendance</h2>
					<span class="dsd-section-sub">{{ filteredEmployees.length }} employees · click a row for the drone view</span>
				</div>
				<div class="dsd-panel dsd-table-wrap">
					<table class="dsd-table">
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
								class="dsd-row-clickable"
								@click="openDrone(emp.name)"
							>
								<td class="dsd-emp-cell">
									<span class="dsd-avatar-sm">
										<img v-if="emp.image" :src="emp.image" :alt="emp.employee_name" />
										<span v-else>{{ initials(emp.employee_name) }}</span>
									</span>
									<span>
										{{ emp.employee_name }}
										<span class="dsd-muted">{{ emp.name }}</span>
									</span>
								</td>
								<td>{{ emp.designation || "—" }}</td>
								<td>{{ emp.department || "—" }}</td>
								<td>{{ emp.shift || "—" }}</td>
								<td>
									<span class="dsd-badge" :class="statusBadgeClass(emp.status)">{{ emp.status }}</span>
								</td>
								<td>{{ shortTime(emp.in_time) }}</td>
								<td>{{ shortTime(emp.out_time) }}</td>
								<td>{{ shortTime(emp.check_in) }}</td>
								<td>{{ shortTime(emp.check_out) }}</td>
								<td>{{ emp.working_hours || "—" }}</td>
								<td>
									<span v-if="emp.late_entry" class="dsd-flag dsd-flag-late">Late</span>
									<span v-if="emp.early_exit" class="dsd-flag dsd-flag-early">Early</span>
									<span v-if="emp.holiday" class="dsd-flag">{{ emp.holiday }}</span>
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

const API = "ds_hrms_changes.api.employee_dashboards";
const date = ref(new Date().toISOString().slice(0, 10));
const data = ref(null);
const loading = ref(false);
const error = ref("");

const filteredEmployees = computed(() => data.value?.employees || []);

const dayParts = computed(() => {
	const value = new Date(`${data.value?.date || new Date().toISOString().slice(0, 10)}T00:00:00`);
	return {
		day: value.getDate(),
		month: value.toLocaleDateString("en", { month: "short" }).toUpperCase(),
		weekday: value.toLocaleDateString("en", { weekday: "long" }),
	};
});

function listUrl(doctype, filters) {
	const slug = String(doctype).toLowerCase().replace(/\s+/g, "-");
	const qs = Object.entries(filters || {})
		.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(typeof v === "object" ? JSON.stringify(v) : v)}`)
		.join("&");
	return `/desk/${slug}${qs ? "?" + qs : ""}`;
}

const dailySpotlight = computed(() => {
	const k = data.value?.kpis || {};
	const total = k.total_employees || 1;
	const rate = Math.round(((k.present || 0) / total) * 100);
	const on = data.value?.date;
	return [
		{ label: "Attendance", value: `${rate}%`, hint: "of active employees", mark: "✓", color: "#047857", tint: "#d1fae5", href: listUrl("Attendance", { attendance_date: on }) },
		{ label: "Present", value: k.present ?? 0, hint: `${k.half_day ?? 0} half day`, mark: "◉", color: "#0f766e", tint: "#ccfbf1", href: listUrl("Attendance", { attendance_date: on, status: "Present" }) },
		{ label: "On leave", value: k.on_leave ?? 0, hint: `${k.on_leave_next_week ?? 0} next week`, mark: "✈", color: "#7c3aed", tint: "#ede9fe", href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Not marked", value: k.not_marked ?? 0, hint: "no attendance yet", mark: "◌", color: "#b45309", tint: "#fef3c7", action: () => showDetailByKey("not_marked") },
		{ label: "Late / early", value: k.late_entries ?? 0, hint: `${k.early_exits ?? 0} early exits`, mark: "◔", color: "#be123c", tint: "#ffe4e6", href: listUrl("Employee Checkin", { log_type: "IN" }) },
		{ label: "Requests", value: k.pending_requests ?? 0, hint: "awaiting approval", mark: "＋", color: "#1d4ed8", tint: "#dbeafe", href: listUrl("Manual Attendance CheckIn Request", { docstatus: 0 }) },
	];
});

const dailyMix = computed(() => {
	const k = data.value?.kpis || {};
	const on = data.value?.date;
	const parts = [
		{ label: "Present", value: k.present || 0, color: "#10b981", href: listUrl("Attendance", { attendance_date: on, status: "Present" }) },
		{ label: "On leave", value: k.on_leave || 0, color: "#3b82f6", href: listUrl("Leave Application", { status: "Approved" }) },
		{ label: "Half day", value: k.half_day || 0, color: "#f59e0b", href: listUrl("Attendance", { attendance_date: on, status: "Half Day" }) },
		{ label: "Absent", value: k.absent || 0, color: "#ef4444", href: listUrl("Attendance", { attendance_date: on, status: "Absent" }) },
		{ label: "Not marked", value: k.not_marked || 0, color: "#94a3b8", href: listUrl("Employee", { status: "Active" }) },
	].filter((part) => part.value > 0);
	const total = Math.max(1, parts.reduce((sum, part) => sum + part.value, 0));
	return parts.map((part) => ({ ...part, pct: Math.round((part.value / total) * 100) }));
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

const shiftRows = computed(() => {
	const rows = data.value?.shifts || [];
	const max = Math.max(1, ...rows.map((r) => r.count || 0));
	return rows
		.map((r) => ({ name: r.shift, count: r.count, pct: Math.round(((r.count || 0) / max) * 100) }))
		.sort((a, b) => b.count - a.count);
});

const markedCount = computed(
	() => (data.value?.employees || []).filter((r) => !["Not Marked", "Holiday", "Weekly Off"].includes(r.status)).length
);
const checkedIn = computed(() => (data.value?.employees || []).filter((r) => r.check_in || r.check_out).length);
const avgHours = computed(() => {
	const hours = (data.value?.employees || []).map((r) => Number(r.working_hours) || 0).filter((h) => h > 0);
	if (!hours.length) return "0";
	return (hours.reduce((a, b) => a + b, 0) / hours.length).toFixed(1);
});

const kpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ key: "all", label: "Active employees", value: k.total_employees ?? 0, hint: "on this site", color: "#374151" },
		{ key: "present", label: "Present", value: k.present ?? 0, hint: "including WFH", color: "#0f9d58" },
		{ key: "absent", label: "Absent", value: k.absent ?? 0, hint: "marked", color: "#dc2626" },
		{ key: "half_day", label: "Half day", value: k.half_day ?? 0, hint: "marked", color: "#b7791f" },
		{ key: "on_leave", label: "On leave", value: k.on_leave ?? 0, hint: "today", color: "#2563eb" },
		{ key: "on_leave_next_week", label: "On leave next week", value: k.on_leave_next_week ?? 0, hint: "approved leave applications", color: "#60a5fa" },
		{ key: "not_marked", label: "Not marked", value: k.not_marked ?? 0, hint: "no attendance yet", color: "#6b7280" },
		{ key: "late", label: "Late entries", value: k.late_entries ?? 0, hint: "attendance flags", color: "#b45309" },
		{ key: "early", label: "Early exits", value: k.early_exits ?? 0, hint: "attendance flags", color: "#7c3aed" },
		{ key: "holidays", label: "Holiday / weekly off", value: k.holidays ?? 0, hint: "from holiday list", color: "#6b7280" },
		{ key: "requests", label: "Pending requests", value: k.pending_requests ?? 0, hint: "need HR approval", color: "#1d4ed8" },
	];
});

const activeKpi = ref(null);

function showDetail(kpi) {
	activeKpi.value = activeKpi.value?.key === kpi.key ? null : kpi;
}

function showDetailByKey(key) {
	const kpi = kpis.value.find((k) => k.key === key);
	if (kpi) {
		activeKpi.value = kpi;
		window.setTimeout(() => {
			const el = document.querySelector(".dd .dsd-table-wrap");
			el?.scrollIntoView({ behavior: "smooth", block: "center" });
		}, 50);
	}
}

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
		return rows.map((r) => employeeRow(r, r.status, `${r.check_in || "—"} / ${r.check_out || "—"}`));
	if (key === "present")
		return rows
			.filter((r) => ["Present", "Work From Home"].includes(r.status))
			.map((r) => employeeRow(r, r.status, `${r.in_time || "—"} / ${r.out_time || "—"}`));
	if (key === "absent") return rows.filter((r) => r.status === "Absent").map((r) => employeeRow(r, "Absent", ""));
	if (key === "half_day")
		return rows.filter((r) => r.status === "Half Day").map((r) => employeeRow(r, "Half Day", r.half_day_status || ""));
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
			detail: `${l.leave_type} · ${formatDate(l.from_date)} – ${formatDate(l.to_date)} · ${l.total_leave_days}d`,
			doctype: "Leave Application",
			name: l.name,
		}));
	if (key === "not_marked") return rows.filter((r) => r.status === "Not Marked").map((r) => employeeRow(r, "Not Marked", ""));
	if (key === "late")
		return rows.filter((r) => r.late_entry).map((r) => employeeRow(r, "Present", `In ${r.in_time || "—"}`));
	if (key === "early")
		return rows.filter((r) => r.early_exit).map((r) => employeeRow(r, "Present", `Out ${r.out_time || "—"}`));
	if (key === "holidays") return rows.filter((r) => r.holiday).map((r) => employeeRow(r, r.holiday, ""));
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

function openDetailRow(row) {
	if (row.doctype && row.name) openDoc(row.doctype, row.name);
	else if (row.drone) openDrone(row.employee);
}

function formatDate(value) {
	if (!value) return "";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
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

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

function openDrone(employee) {
	window.localStorage.setItem("drone_employee", employee);
	window.frappe?.set_route("employee-drone-view");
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
.dd-state {
	padding: 3rem;
	text-align: center;
}
.dd-error {
	color: #b91c1c;
}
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
	grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
@media (max-width: 768px) {
	.dd {
		padding: 0.75rem;
	}
	.dd-hero-date {
		width: 76px !important;
		height: 76px !important;
	}
	.dd-hero-date b {
		font-size: 26px;
	}
	.dd-hero-date span {
		font-size: 9px;
	}
	.dd-visual-grid {
		grid-template-columns: 1fr;
	}
	.dsd-filters .dsd-date {
		width: 100% !important;
	}
}
</style>
