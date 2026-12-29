<template>
	<div class="ae">
		<header class="ae-header">
			<div>
				<h1 class="ae-title">All Employees</h1>
				<p class="ae-subtitle">
					Workforce at a glance · attendance, leave balance and profile details
				</p>
				
			</div>
			<div class="dsd-filters">
						<div class="ae-date-nav">
							<button class="ae-reset-link" :class="{ 'ae-nav-hidden': selectedDate !== todayIso() }" @click="selectedDate = todayIso(); load()">Today</button>
							<button class="ae-plain-arrow" title="Previous day" @click="shiftSelectedDate(-1)">‹</button>
							<div class="ae-cal-wrap">
								<button ref="dateBtn" class="dsd-btn ae-date-btn" title="Pick date" @click.stop="toggleDateCalendar">
									◫ {{ formatDate(selectedDate) }}
								</button>
								<div
									v-if="dateCalOpen"
									class="ae-cal-pop"
									:style="{ top: dateCalPos.top + 'px', left: dateCalPos.left + 'px' }"
									@click.stop
								>
									<div class="ae-cal-head">
										<button class="dsd-btn dsd-btn-ghost" title="Previous month" @click="stepCalMonth(-1)">‹</button>
										<b>{{ calMonthLabel }}</b>
										<button
											class="dsd-btn dsd-btn-ghost"
											title="Next month"
											:disabled="calMonth >= todayIso().slice(0, 7)"
											@click="stepCalMonth(1)"
										>›</button>
									</div>
									<div class="ae-cal-weekdays">
										<span v-for="wd in ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']" :key="wd">{{ wd }}</span>
									</div>
									<div class="ae-cal-grid">
										<button v-for="cell in calCells" :key="cell.iso || 'x' + cell.offset" class="ae-cal-day" :class="{ empty: !cell.iso, selected: cell.iso === selectedDate, today: cell.iso === todayIso(), future: cell.iso && cell.iso > todayIso() }" :disabled="!cell.iso || cell.iso > todayIso()" @click="pickDate(cell.iso)">
											{{ cell.day }}
										</button>
									</div>
									<button class="dsd-btn dsd-btn-ghost" style="width: 100%; margin-top: 6px" @click="pickDate(todayIso())">Today</button>
								</div>
							</div>
							<button class="ae-plain-arrow" title="Next day" :disabled="selectedDate >= todayIso()" @click="shiftSelectedDate(1)">›</button>
						</div>
				<label class="dsd-label" for="ae-department">Department</label>
				<select id="ae-department" v-model="department" class="dsd-select">
					<option v-for="opt in departmentOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<button class="dsd-btn" :disabled="loading" @click="load">
					{{ loading ? "Refreshing…" : "Refresh" }}
				</button>
			</div>
		</header>

		<div v-if="loading && !data" class="dsd-spinner-wrap">
			<div class="dsd-spinner"></div>
			<span>Loading the workforce…</span>
		</div>
		<div v-else-if="error" class="ae-state ae-error">{{ error }}</div>

		<template v-else-if="data">
			<!-- Hero -->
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
						<span class="dsd-chip">{{ data.kpis?.departments ?? 0 }} departments</span>
						<span class="dsd-chip dsd-chip-accent">{{ filtered.length }} shown</span>
					</div>
				</div>
			</section>

			<!-- Page tabs -->
			<div class="dsd-tabs-head dsd-page-tabs">
				<div class="dsd-tabs" role="tablist">
					<button
						class="dsd-tab"
						:class="{ active: activeTab === 'daily' }"
						role="tab"
						:aria-selected="activeTab === 'daily'"
						@click="activeTab = 'daily'"
					>
						Today's Analytics
					</button>
					<button
						class="dsd-tab"
						:class="{ active: activeTab === 'overall' }"
						role="tab"
						:aria-selected="activeTab === 'overall'"
						@click="activeTab = 'overall'"
					>
						Overall Analytics
					</button>
					<button
						class="dsd-tab"
						:class="{ active: activeTab === 'employee' }"
						role="tab"
						:aria-selected="activeTab === 'employee'"
						@click="activeTab = 'employee'"
					>
						Employee Level Analytics
					</button>
				</div>
			</div>

			<template v-if="activeTab === 'overall'">
				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">Overall statistics</h2>
						<span class="dsd-section-sub">click a card to open records</span>
					</div>
					<div class="dsd-kpi-groups ae-uniform-groups">
					<div v-for="group in overallKpis" :key="group.title" class="dsd-kpi-group">
						<h4 class="dsd-kpi-group-title">{{ group.title }}</h4>
						<div class="dsd-kpis">
							<div
								v-for="kpi in group.items"
								:key="kpi.label"
								class="dsd-kpi"
								:class="{ 'dsd-kpi-clickable': kpi.action }"
								:title="kpi.action ? 'Click to view' : ''"
								@click="kpi.action && kpi.action()"
							>
								<div class="dsd-kpi-label">
									<span
										v-if="kpi.icon"
										class="dsd-kpi-icon-chip"
										:style="{ background: kpi.color + '1f', color: kpi.color }"
									>
										<svg class="dsd-kpi-icon" viewBox="0 0 24 24" aria-hidden="true">
											<path
												:d="kpi.icon"
												fill="none"
												stroke="currentColor"
												stroke-width="2.2"
												stroke-linecap="round"
												stroke-linejoin="round"
											/>
										</svg>
									</span>
									{{ kpi.label }}
								</div>
								<div class="dsd-kpi-value" :style="{ color: kpi.color }">{{ kpi.value }}</div>
								<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
							</div>
						</div>
					</div>
					</div>
				</section>
			<div class="ae-visual-grid">

				<section class="dsd-panel">
					<h3 class="dsd-panel-title">
						Headcount by department <span class="dsd-panel-hint">click to view employees</span>
					</h3>
					<div v-if="departmentRows.length" class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: departmentDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ departmentTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<a
								v-for="dept in departmentRows"
								:key="dept.name"
								href="#"
								class="dsd-mix-row clickable"
								:title="'View ' + dept.name + ' employees'"
								@click.prevent="openDepartment(dept.name)"
							>
								<i :style="{ background: dept.color }"></i>
								<span>{{ dept.name }}</span>
								<span class="dsd-muted">{{ dept.pct }}%</span>
								<b>{{ dept.count }}</b>
							</a>
						</div>
					</div>
					<div v-else class="dsd-empty">No departments recorded.</div>
				</section>

				<section class="dsd-panel">
					<h3 class="dsd-panel-title">
						Employees by designation <span class="dsd-panel-hint">click to view employees</span>
					</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: designationDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ designationTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<a
								v-for="part in designationRows"
								:key="part.name"
								href="#"
								class="dsd-mix-row clickable"
								:title="'View ' + part.name + ' employees'"
								@click.prevent="openDesignation(part.name)"
							>
								<i :style="{ background: part.color }"></i>
								<span>{{ part.name }}</span>
								<span class="dsd-muted">{{ part.pct }}%</span>
								<b>{{ part.count }}</b>
							</a>
						</div>
					</div>
				</section>
			</div>

				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">Monthly Attendance Sheet</h2>
						<div class="ae-sheet-nav">
							<button class="ae-reset-link" :class="{ 'ae-nav-hidden': sheetOffset }" @click="stepSheetMonth(-sheetOffset)">This month</button>
							<button class="ae-plain-arrow" title="Previous month" @click="stepSheetMonth(-1)">‹</button>
							<b>{{ attendanceSheet.label }}</b>
							<button class="ae-plain-arrow" title="Next month" @click="stepSheetMonth(1)">›</button>
						</div>
					</div>
					<div class="ae-sheet-wrap" ref="sheetWrap" tabindex="0" aria-label="Monthly Attendance Sheet" @mouseleave="hoverSheetDate = ''">
						<table class="ae-sheet">
							<thead><tr><th class="ae-sheet-name">Employee</th><th v-for="d in attendanceSheet.days" :key="d" :class="{ 'col-selected': d === selectedSheetDay, 'col-hover': d === hoverSheetDay && d !== selectedSheetDay }" :title="sheetDateForDay(d)" @click="selectSheetColumn(d)">{{ d }}</th></tr></thead>
							<tbody>
								<tr
									v-for="row in attendanceSheet.rows"
									:key="row.employee"
									class="ae-sheet-row"
									:class="{ selected: row.employee === selectedSheetEmployee }"
									@click="selectSheetRow(row.employee)"
								>
									<th class="ae-sheet-name">{{ shortName(row.employee_name) }}</th>
									<td
										v-for="cell in row.cells"
										:key="cell.date"
										:data-date="cell.date"
										:class="[
											`ae-cell-${cell.class}`,
											{
												'col-selected': cell.date === selectedSheetDate,
												'col-hover': cell.date === hoverSheetDate && cell.date !== selectedSheetDate,
												intersection:
													row.employee === selectedSheetEmployee && cell.date === selectedSheetDate,
											},
										]"
										:title="`${formatDate(cell.date)}: ${cell.status} — ${shortName(row.employee_name)}`"
										@click.stop="selectSheetCell(row.employee, cell.date)"
										@mouseenter="hoverSheetDate = cell.date"
									>{{ cell.code }}</td>
								</tr>
							</tbody>
						</table>
					</div>
					<div class="ae-sheet-legend">
						<span><i class="ae-cell-present"></i>Present</span>
						<span><i class="ae-cell-leave"></i>Leave</span>
						<span><i class="ae-cell-compoff"></i>Comp Off</span>
						<span><i class="ae-cell-half"></i>Half day</span>
						<span><i class="ae-cell-absent"></i>Absent</span>
						<span><i class="ae-cell-off"></i>Holiday / Weekly off</span>
					</div>
				</section>

			</template>

			<template v-else-if="activeTab === 'daily'">
				<section class="dsd-section">
					<div class="dsd-section-head">
						<h2 class="dsd-section-title">
							Daily statistics · {{ selectedDate <= todayIso() ? formatDate(selectedDate) : formatDate(data.date) }}
						</h2>
						<span class="dsd-section-sub">{{ selectedDate === todayIso() ? "today's workforce state" : "selected day's workforce state" }}</span>
					</div>
					<div class="dsd-kpi-groups ae-uniform-groups">
					<div v-for="group in dailyKpis" :key="group.title" class="dsd-kpi-group">
						<h4 class="dsd-kpi-group-title">{{ group.title }}</h4>
						<div class="dsd-kpis">
							<div
								v-for="kpi in group.items"
								:key="kpi.label"
								class="dsd-kpi"
								:class="{ 'dsd-kpi-clickable': kpi.action }"
								:title="kpi.action ? 'Click to view' : ''"
								@click="kpi.action && kpi.action()"
							>
								<div class="dsd-kpi-label">
									<span
										v-if="kpi.icon"
										class="dsd-kpi-icon-chip"
										:style="{ background: kpi.color + '1f', color: kpi.color }"
									>
										<svg class="dsd-kpi-icon" viewBox="0 0 24 24" aria-hidden="true">
											<path
												:d="kpi.icon"
												fill="none"
												stroke="currentColor"
												stroke-width="2.2"
												stroke-linecap="round"
												stroke-linejoin="round"
											/>
										</svg>
									</span>
									{{ kpi.label }}
								</div>
								<div class="dsd-kpi-value" :style="{ color: kpi.color }">{{ kpi.value }}</div>
								<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
							</div>
						</div>
					</div>
					</div>
				</section>
			<div class="ae-daily-chart-grid">
				<section class="dsd-panel">
					<h3 class="dsd-panel-title">
						{{ selectedDate === todayIso() ? "Today's" : "Selected day's" }} status mix <span class="dsd-panel-hint">click a row to drill down</span>
					</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut" :style="{ background: allDonutStyle }">
							<div class="dsd-donut-hole">
								<b>{{ allMixTotal }}</b><span>employees</span>
							</div>
						</div>
						<div class="dsd-mix-legend">
							<a
								v-for="part in allMix"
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
					<h3 class="dsd-panel-title">Employees on leave — next 7 days</h3>
					<div v-if="leaveNextWeek.length" class="ae-leave-list">
						<div
							v-for="lv in leaveNextWeek"
							:key="lv.name"
							class="ae-leave-row"
							title="Open Employee Track Record"
							@click="openDaily(lv.employee)"
						>
							<b>{{ shortName(lv.employee_name) }}</b>
							<span class="dsd-badge dsd-badge-blue">{{ lv.leave_type }}</span>
							<span class="dsd-muted">{{ formatDate(lv.from_date) }} – {{ formatDate(lv.to_date) }}</span>
							<b>{{ lv.total_leave_days }}d</b>
						</div>
					</div>
					<div v-else class="dsd-empty">No approved leave in the next 7 days.</div>
				</section>
			</div>

				<section class="dsd-panel" style="margin-top: 0.9rem">
					<div class="ae-tl-head">
						<h3 class="dsd-panel-title" style="margin: 0">
							{{ selectedDate === todayIso() ? "Today's" : "Selected day's" }} timeline
						</h3>
						<div class="ae-tl-legend" aria-label="Timeline legend">
							<span><i class="ae-lg-seg"></i>Worked</span>
							<span><i class="ae-lg-open"></i>Still in</span>
							<span><i class="ae-lg-shift"></i>Shift</span>
							<span><i class="ae-lg-grace"></i>Grace</span>
							<span><i class="ae-lg-ot"></i>Overtime</span>
						</div>
					</div>
					<div v-if="timelineChart.length" class="ae-tl-chart">
						<div class="ae-tl-canvas">
						<div class="ae-tl-axis">
							<span>00:00</span><span>03:00</span><span>06:00</span><span>09:00</span><span>12:00</span><span>15:00</span><span>18:00</span><span>21:00</span><span>24:00</span>
						</div>
						<div class="ae-tl-rows">
						<div v-for="row in timelineChart" :key="row.employee" class="ae-tl-row">
							<span class="ae-tl-name" :title="row.employee_name">{{ shortName(row.employee_name) }}</span>
							<span v-if="row.shiftLabel" class="ae-tl-shift" :title="row.shiftTitle">{{ row.shiftLabel }}</span>
							<div class="ae-tl-track">
								<span v-if="row.nowPct != null" class="ae-tl-now" :style="{ left: row.nowPct + '%' }" title="Now"></span>
								<span v-if="row.shiftBand" class="ae-tl-shift-edge start" :style="{ left: row.shiftBand.graceStartPct + '%' }" :title="row.shiftBand.graceStartTitle"></span>
								<span v-if="row.shiftBand" class="ae-tl-shift-edge end" :style="{ left: row.shiftBand.graceEndPct + row.shiftBand.graceEndWidthPct + '%' }" :title="row.shiftBand.graceEndTitle"></span>
								<span v-if="row.shiftBand" class="ae-tl-shift-band ae-tl-band-grace-start" :style="{ left: row.shiftBand.graceStartPct + '%', width: row.shiftBand.graceStartWidthPct + '%' }" :title="row.shiftBand.graceStartTitle"></span>
								<span v-if="row.shiftBand" class="ae-tl-shift-band ae-tl-band-core" :style="{ left: row.shiftBand.coreFromPct + '%', width: row.shiftBand.coreWidthPct + '%' }" :title="row.shiftBand.coreTitle"></span>
								<span v-if="row.shiftBand" class="ae-tl-shift-band ae-tl-band-grace-end" :style="{ left: row.shiftBand.graceEndPct + '%', width: row.shiftBand.graceEndWidthPct + '%' }" :title="row.shiftBand.graceEndTitle"></span>
								<span v-if="row.overtimeBand" class="ae-tl-overtime-band" :style="{ left: row.overtimeBand.fromPct + '%', width: row.overtimeBand.widthPct + '%' }" :title="row.overtimeBand.title"></span>
									<i
										v-for="(seg, i) in row.segments"
										:key="'s' + i"
										class="ae-tl-seg"
										:class="{ open: seg.open }"
										:style="{ left: seg.fromPct + '%', width: seg.widthPct + '%' }"
										:title="seg.title"
									>
										<span v-if="seg.label" class="ae-tl-seg-label" :title="seg.title">{{ seg.label }}</span>
										<span v-if="seg.showEdgeLabels" class="ae-tl-edge" :style="{ left: seg.edgeStartPct + '%' }" :title="seg.title">{{ seg.edgeLabel }}</span>
									</i>
								<b
									v-for="(p, i) in row.punches"
									:key="'p' + i"
									class="ae-tl-dot"
									:class="p.type === 'IN' ? 'in' : 'out'"
									:style="{ left: p.pct + '%' }"
									:title="p.title"
								></b>
							</div>
							<span v-if="row.outsideLabel" class="ae-tl-outside" :title="row.outsideTitle">{{ row.outsideLabel }}</span>
							<b v-if="row.totalLabel" class="ae-tl-row-total" :title="row.totalTitle">{{ row.totalLabel }}</b>
						</div>
						</div>
						</div>
					</div>
					<div v-else class="dsd-empty">No check-ins or check-outs recorded for the selected date.</div>
				</section>
			</template>

			<template v-else>
				<!-- Search + department filter above the cards -->
				<div class="ae-card-controls">
					<input
						v-model="search"
						type="search"
						class="dsd-input ae-search"
						placeholder="Search employees by name, ID, department or shift…"
						aria-label="Search employees"
					/>
					<select v-model="department" class="dsd-select ae-dept-select" aria-label="Department">
						<option v-for="opt in departmentOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
					</select>
				</div>

				<div class="dsd-section-head" style="margin-bottom: 0.75rem">
					<h2 class="dsd-section-title">Employees</h2>
					<span class="dsd-section-sub">
						{{ cardRows.length }} shown
						<span v-if="focusStatus" class="dsd-badge dsd-badge-blue" style="cursor: pointer" title="Clear filter" @click="focusStatus = ''">
							{{ focusStatus }} ×
						</span>
						<span v-if="designation" class="dsd-badge dsd-badge-blue" style="cursor: pointer" title="Clear designation filter" @click="designation = ''">
							{{ designation }} ×
						</span>
					</span>
				</div>

				<div class="ae-cards">
					<article
						v-for="emp in cardRows"
						:key="emp.name"
						class="ae-emp-card"
						title="Open Employee Track Record"
						@click="openDaily(emp.name)"
					>
						<div class="ae-emp-top">
							<span class="ae-emp-photo">
								<img v-if="emp.image" :src="emp.image" :alt="emp.employee_name" />
								<span v-else>{{ initials(emp.employee_name) }}</span>
							</span>
							<div class="ae-emp-ident">
								<div class="ae-emp-name-row">
									<b class="ae-emp-name" :title="emp.employee_name">{{ shortName(emp.employee_name) }}</b>
									<span class="dsd-badge ae-emp-status" :class="statusBadgeClass(emp.attendance_status)">{{ emp.attendance_status }}</span>
								</div>
								<div class="ae-emp-dept" :title="emp.department || '—'">{{ emp.department || "—" }}</div>
							</div>
						</div>

						<div class="ae-emp-times">
							<div>
								<span>First check-in</span>
								<b>{{ shortTime(emp.first_check_in || emp.in_time) }}</b>
							</div>
							<div>
								<span>Last checkout</span>
								<b>{{ shortTime(emp.last_check_out) }}</b>
							</div>
						</div>

						<div class="ae-emp-kpis">
							<div class="ae-emp-kpi">
								<span>Worked</span>
								<b>{{ workedLabel(emp.worked_mins) }}</b>
							</div>
							<div class="ae-emp-kpi">
								<span>Sessions</span>
								<b>{{ emp.sessions ?? 0 }}</b>
							</div>
							<div class="ae-emp-kpi">
								<span>Out time</span>
								<b>{{ workedLabel(emp.out_mins) }}</b>
							</div>
						</div>
					</article>
					<div v-if="!cardRows.length" class="dsd-empty">No employees match the current filters.</div>
				</div>
			</template>
		</template>

		<div v-if="trackOpen" class="ae-track-overlay" @click.self="closeTrack">
			<div class="ae-track-modal">
				<div class="ae-track-head">
					<b>Employee Track Record · {{ formatDate(trackDate) }}</b>
					<span class="dsd-muted">{{ trackEmployee }}</span>
					<a class="ae-track-open" :href="trackSrc" target="_blank">Open full page ↗</a>
					<button class="ae-track-close" title="Close" @click="closeTrack">×</button>
				</div>
				<div class="ae-track-body">
					<EmployeeTrackRecord
						v-if="trackOpen && trackEmployee"
						:key="trackEmployee + '|' + trackDate"
						:employee="trackEmployee"
						:date="trackDate"
						@date-change="onTrackDateChange"
					/>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import EmployeeTrackRecord from "./EmployeeTrackRecord.vue";

const API = "ds_hrms_changes.api.employee_dashboards";
const activeTab = ref("daily");
const search = ref("");
function initialDepartmentFromUrl() {
	return new URLSearchParams(window.location.search).get("department") || "";
}
const department = ref(initialDepartmentFromUrl());
const focusStatus = ref("");
const sheetOffset = ref(0);
function todayIso() {
	const d = new Date();
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
		d.getDate()
	).padStart(2, "0")}`;
}
function initialDateFromUrl() {
	const value = new URLSearchParams(window.location.search).get("date");
	if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return todayIso();
	return value <= todayIso() ? value : todayIso();
}
const selectedDate = ref(initialDateFromUrl());
const designation = ref("");
const data = ref(null);
const loading = ref(false);
const error = ref("");

const departments = computed(() =>
	[...new Set((data.value?.employees || []).map((e) => e.department).filter(Boolean))].sort()
);
const departmentOptions = computed(() => [
	{ label: "All departments", value: "" },
	...departments.value.map((dept) => ({ label: dept, value: dept })),
]);

const filtered = computed(() => {
	const dept = department.value;
	return (data.value?.employees || []).filter((emp) => !dept || emp.department === dept);
});
const cardRows = computed(() => {
	const term = search.value.trim().toLowerCase();
	return filtered.value.filter((emp) => {
		if (focusStatus.value && emp.attendance_status !== focusStatus.value) return false;
		if (designation.value === "Unspecified" && emp.designation) return false;
		if (designation.value && designation.value !== "Unspecified" && emp.designation !== designation.value) return false;
		if (!term) return true;
		return [emp.employee_name, emp.name, emp.department, emp.designation, emp.shift]
			.some((v) => String(v || "").toLowerCase().includes(term));
	});
});

function listUrl(doctype, filters) {
	const slug = String(doctype).toLowerCase().replace(/\s+/g, "-");
	const qs = Object.entries(filters || {})
		.filter(([, v]) => v !== null && v !== undefined && v !== "")
		.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(typeof v === "object" ? JSON.stringify(v) : v)}`)
		.join("&");
	return `/desk/${slug}${qs ? "?" + qs : ""}`;
}

function shiftSelectedDate(delta) {
	const d = new Date(`${selectedDate.value}T00:00:00`);
	if (isNaN(d)) return;
	d.setDate(d.getDate() + delta);
	const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
		d.getDate()
	).padStart(2, "0")}`;
	if (iso > todayIso()) return;
	selectedDate.value = iso;
	load();
}

const dateBtn = ref(null);
const dateCalOpen = ref(false);
const dateCalPos = ref({ top: 0, left: 0 });
function parseIso(iso) {
	const [y, m, d] = String(iso).split("-").map(Number);
	return new Date(y, m - 1, d);
}
function toIso(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
		d.getDate()
	).padStart(2, "0")}`;
}
const calMonth = ref(todayIso().slice(0, 7)); // YYYY-MM
const calMonthLabel = computed(() => {
	const [y, m] = calMonth.value.split("-").map(Number);
	return new Date(y, m - 1, 1).toLocaleDateString("en", { month: "long", year: "numeric" });
});
const calCells = computed(() => {
	const [y, m] = calMonth.value.split("-").map(Number);
	const first = new Date(y, m - 1, 1);
	const lead = (first.getDay() + 6) % 7; // Monday-first offset
	const daysInMonth = new Date(y, m, 0).getDate();
	const cells = [];
	for (let i = 0; i < lead; i++) cells.push({ iso: "", day: "", offset: i });
	for (let d = 1; d <= daysInMonth; d++) {
		cells.push({ iso: toIso(new Date(y, m - 1, d)), day: d, offset: lead + d });
	}
	return cells;
});
function toggleDateCalendar() {
	if (dateCalOpen.value) {
		dateCalOpen.value = false;
		return;
	}
	if (selectedDate.value) calMonth.value = selectedDate.value.slice(0, 7);
	const rect = dateBtn.value?.getBoundingClientRect();
	if (rect) {
		const width = 288;
		dateCalPos.value = {
			top: rect.bottom + 6,
			left: Math.max(8, Math.min(rect.right - width, window.innerWidth - width - 8)),
		};
	}
	dateCalOpen.value = true;
}
function closeDateCalendar() {
	dateCalOpen.value = false;
}
function stepCalMonth(delta) {
	const [y, m] = calMonth.value.split("-").map(Number);
	const idx = (y * 12 + (m - 1)) + delta;
	const next = `${Math.floor(idx / 12)}-${String((idx % 12) + 1).padStart(2, "0")}`;
	if (next > todayIso().slice(0, 7)) return;
	calMonth.value = next;
}
function pickDate(iso) {
	if (!iso || iso > todayIso()) return;
	selectedDate.value = iso;
	dateCalOpen.value = false;
	load();
}
function onDocumentClickForCal() {
	if (dateCalOpen.value) closeDateCalendar();
}

function stepSheetMonth(delta) {
	sheetOffset.value += delta;
	load();
}

function openDepartment(name) {
	department.value = name;
	activeTab.value = "employee";
}

function openDesignation(name) {
	designation.value = name;
	activeTab.value = "employee";
}

function focusOn(status) {
	focusStatus.value = focusStatus.value === status ? "" : status;
	activeTab.value = "employee";
	window.setTimeout(() => {
		document.querySelector(".ae .dsd-table-wrap")?.scrollIntoView({ behavior: "smooth", block: "center" });
	}, 50);
}

const allMix = computed(() => {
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

const departmentRows = computed(() => {
	const counts = {};
	(data.value?.employees || []).forEach((emp) => {
		if (emp.department) counts[emp.department] = (counts[emp.department] || 0) + 1;
	});
	const palette = ["#6366f1", "#10b981", "#f59e0b", "#3b82f6", "#ef4444", "#8b5cf6", "#06b6d4", "#f97316"];
	const entries = Object.entries(counts)
		.map(([name, count]) => ({ name, count }))
		.sort((a, b) => b.count - a.count);
	const total = Math.max(1, entries.reduce((sum, e) => sum + e.count, 0));
	return entries.map((e, i) => ({
		...e,
		color: palette[i % palette.length],
		pct: Math.round((e.count / total) * 100),
	}));
});

const designationRows = computed(() => {
	const counts = {};
	(data.value?.employees || []).forEach((emp) => {
		const name = emp.designation || "Unspecified";
		counts[name] = (counts[name] || 0) + 1;
	});
	const palette = ["#6366f1", "#10b981", "#f59e0b", "#3b82f6", "#ef4444", "#8b5cf6", "#06b6d4", "#f97316"];
	const entries = Object.entries(counts)
		.map(([name, count]) => ({ name, count }))
		.sort((a, b) => b.count - a.count);
	const total = Math.max(1, entries.reduce((sum, e) => sum + e.count, 0));
	return entries.map((e, i) => ({
		...e,
		color: palette[i % palette.length],
		pct: Math.round((e.count / total) * 100),
	}));
});
const designationTotal = computed(() => designationRows.value.reduce((sum, e) => sum + e.count, 0));
const designationDonutStyle = computed(() => {
	const total = designationTotal.value || 1;
	let start = 0;
	const parts = designationRows.value.map((part) => {
		const end = start + (part.count / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const departmentTotal = computed(() => departmentRows.value.reduce((sum, e) => sum + e.count, 0));
const departmentDonutStyle = computed(() => {
	const total = departmentTotal.value || 1;
	let start = 0;
	const parts = departmentRows.value.map((part) => {
		const end = start + (part.count / total) * 100;
		const slice = `${part.color} ${start}% ${end}%`;
		start = end;
		return slice;
	});
	return parts.length ? `conic-gradient(${parts.join(", ")})` : "#e5e7eb";
});

const overallKpis = computed(() => {
	const k = data.value?.kpis || {};
	const rows = data.value?.employees || [];
	const totalBalance = Math.round(rows.reduce((sum, r) => sum + (r.leave?.total || 0), 0) * 10) / 10;
	return [
		{
			title: "Workforce",
			items: [
				{ label: "Employees", icon: "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75", value: k.total_employees ?? 0, hint: "active employees", color: "#374151", action: () => (department.value = "", focusStatus.value = "") },
				{ label: "Departments", icon: "M3 21h18M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M15 9h4a2 2 0 0 1 2 2v10M9 7h2M9 11h2M9 15h2", value: k.departments ?? 0, hint: "with active employees", color: "#1d4ed8", action: () => window.frappe?.set_route("List", "Department") },
			],
		},
		{
			title: "Leave",
			items: [
				{ label: "Total leave balance", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2", value: totalBalance, hint: "days across the team", color: "#2563eb" },
				{ label: "Avg leave balance", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2M12 12v6M9.5 15.5h5", value: k.avg_leave_balance ?? 0, hint: "days per employee", color: "#0f766e", action: () => window.frappe?.set_route("List", "Leave Application", { status: "Approved" }) },
			],
		},
		{
			title: "Timing",
			items: [
				{ label: "Late entries (this month)", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2", value: k.late_entries_month ?? 0, hint: "attendance records", color: "#b45309", action: () => window.frappe?.set_route("List", "Attendance", { late_entry: 1 }) },
				{ label: "Early exits (this month)", icon: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9", value: k.early_exits_month ?? 0, hint: "attendance records", color: "#7c3aed", action: () => window.frappe?.set_route("List", "Attendance", { early_exit: 1 }) },
			],
		},
		{
			title: "Activity (overall)",
			items: [
				{ label: "Overtime requests", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2", value: k.overtime_requests_total ?? 0, hint: "all requests", color: "#7c3aed", action: () => window.frappe?.set_route("List", "Overtime Request") },
				{ label: "Manual attendance requests", icon: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5M12 7v5l4 2", value: k.manual_requests_total ?? 0, hint: "all requests", color: "#b45309", action: () => window.frappe?.set_route("List", "Manual Attendance CheckIn Request") },
			],
		},
	];
});

const attendanceSheet = computed(() => data.value?.attendance_sheet || { label: "", days: [], rows: [] });
const selectedSheetEmployee = ref("");
const selectedSheetDate = ref("");
const hoverSheetDate = ref("");
const sheetWrap = ref(null);
const selectedSheetDay = computed(() => {
	if (!selectedSheetDate.value) return null;
	const parts = selectedSheetDate.value.split("-").map(Number);
	if (parts.length !== 3 || parts.some((n) => isNaN(n))) return null;
	return parts[2];
});
const hoverSheetDay = computed(() => {
	if (!hoverSheetDate.value) return null;
	const parts = hoverSheetDate.value.split("-").map(Number);
	if (parts.length !== 3 || parts.some((n) => isNaN(n))) return null;
	return parts[2];
});
function sheetDefaultDate() {
	const cells = attendanceSheet.value?.rows?.[0]?.cells || [];
	const dates = cells.map((c) => c.date).filter(Boolean);
	if (!dates.length) return "";
	if (dates.includes(selectedDate.value)) return selectedDate.value;
	const today = todayIso();
	if (dates.includes(today)) return today;
	return dates[0];
}
// Highlight the selected day by default: follows the dashboard date and
// resets sensibly when the sheet month changes. Clicking a column/cell
// still moves/toggles it (and Esc clears) until the next load.
watch([selectedDate, attendanceSheet], () => {
	const d = sheetDefaultDate();
	if (d) selectedSheetDate.value = d;
});
function sheetDateForDay(day) {
	const cells = attendanceSheet.value?.rows?.[0]?.cells || [];
	const cell = cells.find((c) => Number(c.date.slice(8, 10)) === Number(day));
	return cell ? formatDate(cell.date) : String(day || "");
}
function selectSheetRow(employee) {
	selectedSheetEmployee.value = selectedSheetEmployee.value === employee ? "" : employee;
}
function selectSheetColumn(dayOrIso) {
	const iso =
		typeof dayOrIso === "string" && dayOrIso.includes("-")
			? dayOrIso
			: (() => {
					const cells = attendanceSheet.value?.rows?.[0]?.cells || [];
					const cell = cells.find((c) => Number(c.date.slice(8, 10)) === Number(dayOrIso));
					return cell ? cell.date : "";
				})();
	if (!iso) return;
	selectedSheetDate.value = selectedSheetDate.value === iso ? "" : iso;
}
function selectSheetCell(employee, date) {
	selectedSheetEmployee.value = employee;
	selectedSheetDate.value = selectedSheetDate.value === date ? "" : date;
}
function clearSheetSelection() {
	selectedSheetEmployee.value = "";
	selectedSheetDate.value = "";
}
function onSheetKeydown(event) {
	if (event.key === "Escape") {
		clearSheetSelection();
		return;
	}
	const rows = attendanceSheet.value?.rows || [];
	if (!rows.length) return;
	const idx = rows.findIndex((r) => r.employee === selectedSheetEmployee.value);
	let next = -1;
	if (event.key === "ArrowDown") next = idx < 0 ? 0 : Math.min(rows.length - 1, idx + 1);
	else if (event.key === "ArrowUp") next = idx < 0 ? rows.length - 1 : Math.max(0, idx - 1);
	else if (event.key === "Home") next = 0;
	else if (event.key === "End") next = rows.length - 1;
	if (next < 0) return;
	event.preventDefault();
	selectedSheetEmployee.value = rows[next].employee;
	if (event.key === "ArrowDown" || event.key === "ArrowUp") {
		const cells = rows[next]?.cells || [];
		if (!selectedSheetDate.value || !cells.some((c) => c.date === selectedSheetDate.value)) {
			selectedSheetDate.value = cells[0]?.date || "";
		}
		if (selectedSheetDate.value) {
			window.setTimeout(() => {
				sheetWrap.value
					?.querySelector(`.ae-sheet-row.selected [data-date="${selectedSheetDate.value}"]`)
					?.scrollIntoView({ block: "nearest", inline: "nearest" });
			}, 0);
			return;
		}
	}
	window.setTimeout(() => {
		sheetWrap.value
			?.querySelector(".ae-sheet-row.selected")
			?.scrollIntoView({ block: "nearest", inline: "nearest" });
	}, 0);
}

const leaveNextWeek = computed(() => data.value?.on_leave_next_week_employees || []);
const todayTimeline = computed(() => data.value?.today_timeline || []);
const timelineChart = computed(() => {
	const toMins = (value) => {
		const d = new Date(String(value).replace(" ", "T"));
		return d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
	};
	const pct = (mins) => (mins / 1440) * 100;
	const byEmployee = new Map();
	(todayTimeline.value || []).forEach((ev) => {
		if (!byEmployee.has(ev.employee)) {
			byEmployee.set(ev.employee, {
				employee: ev.employee,
				employee_name: ev.employee_name,
				events: [],
				shift_window: ev.shift_window || {},
			});
		}
		byEmployee.get(ev.employee).events.push(ev);
	});
	const isToday = data.value?.date === new Date().toISOString().slice(0, 10);
	const now = new Date();
	const nowMins = now.getHours() * 60 + now.getMinutes();
	const lastMins = todayTimeline.value.length
		? Math.max(...todayTimeline.value.map((ev) => toMins(ev.time)))
		: 0;
	const openEnd = Math.min(1440, Math.max(lastMins, isToday ? nowMins : 0));
	return [...byEmployee.values()]
		.map((emp) => {
			const segments = [];
			let start = null;
			let startRaw = null;
			emp.events.forEach((ev) => {
				if (ev.log_type === "IN") {
					start = toMins(ev.time);
					startRaw = ev.time;
				} else if (ev.log_type === "OUT" && start != null) {
					const end = toMins(ev.time);
					const durMins = Math.max(0, Math.round(end - start));
					const sw = emp.shift_window || {};
					const otStart = sw.overtime_start ? toMins(sw.overtime_start) : null;
					const overtimeMins =
						otStart != null && end > otStart ? Math.round(end - otStart) : 0;
					segments.push({
						fromPct: pct(start),
						widthPct: Math.max(0.6, pct(end) - pct(start)),
						open: false,
						startLabel: shortTime(startRaw),
						endLabel: shortTime(ev.time),
						worked_mins: durMins,
						workedLabel: workedLabel(durMins),
						overtimeLabel: overtimeMins > 0 ? workedLabel(overtimeMins) : "",
						title: `${shortTime(startRaw)} – ${shortTime(ev.time)} · ${workedLabel(durMins)} worked` + (typeof overtimeMins !== 'undefined' && overtimeMins > 0 ? ` · OT ${workedLabel(overtimeMins)}` : ''),
					});
					start = null;
					startRaw = null;
				}
			});
			if (start != null) {
				const openMins = Math.max(0, Math.round(openEnd - start));
				const swOpen = emp.shift_window || {};
				const otStartOpen = swOpen.overtime_start ? toMins(swOpen.overtime_start) : null;
				const overtimeMins =
					otStartOpen != null && openEnd > otStartOpen
						? Math.round(openEnd - otStartOpen)
						: 0;
				segments.push({
					fromPct: pct(start),
					widthPct: Math.max(0.6, pct(openEnd) - pct(start)),
					open: true,
					startLabel: shortTime(startRaw),
					endLabel: "still in",
					worked_mins: openMins,
					workedLabel: workedLabel(openMins),
					overtimeLabel: overtimeMins > 0 ? workedLabel(overtimeMins) : "",
					title: `${shortTime(startRaw)} – still in · ${workedLabel(openMins)} so far` + (typeof overtimeMins !== 'undefined' && overtimeMins > 0 ? ` · OT ${workedLabel(overtimeMins)}` : ''),
				});
			}
			const workedTotal = segments.reduce(
				(sum, seg) => sum + (seg.worked_mins || 0),
				0
			);
			const totalLabel = workedLabel(workedTotal);
			const totalTitle = `${emp.employee_name}: ${workedTotal ? workedLabel(workedTotal) + " worked" : "0m worked"} · ${segments.length} session${segments.length === 1 ? "" : "s"} · ${emp.events.length} punches`;
			const outsideSeg = segments.length === 1 ? segments[0] : null;
			const sw = emp.shift_window || {};
			const shiftBand = sw.shift_start && sw.shift_end ? (() => {
				const ss = toMins(sw.shift_start);
				const se = toMins(sw.shift_end);
				const lgEnd = sw.late_grace_end ? toMins(sw.late_grace_end) : ss;
				const egStart = sw.early_grace_start ? toMins(sw.early_grace_start) : se;
				const coreFrom = lgEnd;
				const coreTo = egStart > coreFrom ? egStart : se;
				return {
					graceStartPct: pct(ss),
					graceStartWidthPct: Math.max(0, pct(lgEnd) - pct(ss)),
					coreFromPct: pct(coreFrom),
					coreWidthPct: Math.max(0, pct(coreTo) - pct(coreFrom)),
					graceEndPct: pct(coreTo),
					graceEndWidthPct: Math.max(0, pct(se) - pct(coreTo)),
					graceStartTitle: sw.late_grace_minutes > 0 ? `Late-entry grace: ${shortTime(sw.shift_start)} – ${shortTime(sw.late_grace_end)} · ${sw.late_grace_minutes}m` : `Shift starts ${shortTime(sw.shift_start)}`,
					coreTitle: `Shift ${shortTime(sw.shift_start)} – ${shortTime(sw.shift_end)}`,
					graceEndTitle: sw.early_grace_minutes > 0 ? `Early-exit grace: ${shortTime(sw.early_grace_start)} – ${shortTime(sw.shift_end)} · ${sw.early_grace_minutes}m` : `Shift ends ${shortTime(sw.shift_end)}`,
				};
			})() : null;
			const overtimeBand = sw.overtime_start && sw.shift_end ? (() => {
				const otStart = toMins(sw.overtime_start);
				const lastOutMins = emp.events.length ? Math.max(...emp.events.map((e) => toMins(e.time))) : 0;
				const otEnd = Math.max(otStart, lastOutMins);
				const otMins = Math.max(0, Math.round(otEnd - otStart));
				return otMins > 0 ? {
					fromPct: pct(otStart),
					widthPct: Math.max(0, pct(otEnd) - pct(otStart)),
					title: `Overtime from ${shortTime(sw.overtime_start)} · ${workedLabel(otMins)} OT (after ${sw.overtime_threshold_minutes}m threshold)`,
				} : null;
			})() : null;
			const shiftLabel = sw.shift_start && sw.shift_end ? shortTime(sw.shift_start) + " – " + shortTime(sw.shift_end) : "";
			const shiftTitle = sw.shift ? `${sw.shift}: ${shiftLabel}${sw.late_grace_minutes ? ` · late grace ${sw.late_grace_minutes}m` : ""}${sw.early_grace_minutes ? ` · early grace ${sw.early_grace_minutes}m` : ""}` : shiftLabel;
			return {
				employee: emp.employee,
				employee_name: emp.employee_name,
				nowPct: isToday ? pct(Math.min(1440, nowMins)) : null,
				shiftBand,
				overtimeBand,
				shiftLabel,
				shiftTitle,
				segments: segments.map((seg) => {
					const fullLabel = `${seg.startLabel} – ${seg.endLabel} · ${seg.workedLabel}` + (seg.overtimeLabel ? ` · OT ${seg.overtimeLabel}` : "");
					const shortLabel = seg.overtimeLabel ? `${seg.workedLabel} · OT ${seg.overtimeLabel}` : seg.workedLabel;
					return {
						...seg,
						label:
							seg.widthPct >= 16
								? fullLabel
								: seg.widthPct >= 6.5
									? shortLabel
									: "",
						showEdgeLabels: seg.widthPct < 6.5,
						edgeStartPct: seg.fromPct,
						edgeEndPct: seg.fromPct + seg.widthPct,
						edgeLabel: `${seg.startLabel} – ${seg.endLabel}`,
					};
				}),
				outsideLabel: outsideSeg && outsideSeg.widthPct < 6.5 ? outsideSeg.workedLabel : "",
				outsideTitle: outsideSeg ? outsideSeg.title : "",
				// Single session already shows its worked time inside the bar (or above it);
				// repeating it in the row-end chip reads as a duplicate.
				totalLabel: segments.length === 1 ? "" : totalLabel,
				totalTitle,
				punches: emp.events.map((ev) => ({
					time: ev.time,
					type: ev.log_type,
					pct: pct(toMins(ev.time)),
					title: `${shortTime(ev.time)} ${ev.log_type === "IN" ? "Checked in" : "Checked out"}`,
				})),
				first: emp.events.length ? toMins(emp.events[0].time) : 0,
			};
		})
		.sort((a, b) => a.first - b.first);
});

function avgTimeOf(values) {
	const secs = (values || [])
		.filter(Boolean)
		.map((v) => {
			const d = new Date(String(v).replace(" ", "T"));
			return d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
		})
		.filter((n) => !isNaN(n));
	if (!secs.length) return "—";
	const avg = Math.round(secs.reduce((a, b) => a + b, 0) / secs.length);
	return `${String(Math.floor(avg / 60)).padStart(2, "0")}:${String(avg % 60).padStart(2, "0")}`;
}

const dailyKpis = computed(() => {
	const k = data.value?.kpis || {};
	const rows = data.value?.employees || [];
	const checkedInToday = rows.filter((r) => r.first_check_in || r.check_in).length;
	const avgInToday = avgTimeOf(rows.map((r) => r.first_check_in || r.check_in));
	const avgOutToday = avgTimeOf(rows.map((r) => r.last_check_out));
	const totalPending = (k.pending_manual_requests || 0) + (k.pending_leave_requests || 0) + (k.pending_overtime_requests || 0);
	return [
		{
			title: "Attendance",
			items: [
				{ label: "Present today", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M8.5 12.5l2.5 2.5 5-5", value: k.present ?? 0, hint: "live check-ins + WFH", color: "#0f9d58", action: () => focusOn("Present") },
				{ label: "Absent", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M15 9l-6 6M9 9l6 6", value: k.absent ?? 0, hint: "marked", color: "#dc2626", action: () => focusOn("Absent") },
				{ label: "Not marked", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3M12 17h.01", value: k.not_marked ?? 0, hint: "no punch yet (live)", color: "#6b7280", action: () => focusOn("Not Marked") },
				{ label: "Checked in today", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M8.5 12.5l2.5 2.5 5-5", value: checkedInToday, hint: "live punches today", color: "#0891b2" },
			],
		},
		{
			title: "Leave",
			items: [
				{ label: "On leave", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2", value: k.on_leave ?? 0, hint: "today", color: "#2563eb", action: () => focusOn("On Leave") },
				{ label: "Half day", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 2v20", value: k.half_day ?? 0, hint: "marked", color: "#b7791f", action: () => focusOn("Half Day") },
				{ label: "Leave requests pending", icon: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M12 18v-6M9 15l3 3 3-3", value: k.pending_leave_requests ?? 0, hint: "awaiting approval", color: "#2563eb", action: () => window.frappe?.set_route("List", "Leave Application", { status: "Open" }) },
				{ label: "On leave next 7 days", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2M12 12v6M15 15l-3 3-3-3", value: k.on_leave_next_week ?? 0, hint: "approved applications", color: "#0891b2", action: () => window.frappe?.set_route("List", "Leave Application", { status: "Approved" }) },
			],
		},
		{
			title: "Timing",
			items: [
				{ label: "Late entries", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2", value: k.late_entries ?? 0, hint: "first punch vs shift start (live)", color: "#b45309", action: () => window.frappe?.set_route("List", "Employee Checkin", { log_type: "IN" }) },
				{ label: "Early exits", icon: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9", value: k.early_exits ?? 0, hint: "attendance flags", color: "#7c3aed", action: () => window.frappe?.set_route("List", "Employee Checkin", { log_type: "OUT" }) },
				{ label: "Avg check-in today", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2M8.5 12.5l2.5 2.5 5-5", value: avgInToday, hint: "average first punch", color: "#0f766e" },
				{ label: "Avg check-out today", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M16 18l-4-4-4 4M12 9v7", value: avgOutToday, hint: "average last punch", color: "#2563eb" },
			],
		},
		{
			title: "Requests pending approval",
			items: [
				{ label: "Manual requests pending", icon: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5M12 7v5l4 2", value: k.pending_manual_requests ?? 0, hint: "awaiting approval", color: "#b45309", action: () => window.frappe?.set_route("List", "Manual Attendance CheckIn Request", { status: "Pending" }) },
				{ label: "Overtime requests pending", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2", value: k.pending_overtime_requests ?? 0, hint: "awaiting HR decision", color: "#7c3aed", action: () => window.frappe?.set_route("List", "Overtime Request", { hr_decision: "Pending" }) },
				{ label: "Total pending requests", icon: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5M12 7v5l4 2", value: totalPending, hint: "manual + leave + overtime", color: "#dc2626" },
				{ label: "Overtime requests (total)", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2", value: k.overtime_requests_total ?? 0, hint: "all requests", color: "#7c3aed", action: () => window.frappe?.set_route("List", "Overtime Request") },
			],
		},
	];
});

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function workedLabel(mins) {
	const m = Number(mins || 0);
	return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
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

function shortName(name) {
	const parts = String(name || "").trim().split(/\s+/).filter(Boolean);
	return parts.length > 2 ? `${parts[0]} ${parts[parts.length - 1]}` : parts.join(" ");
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

const trackOpen = ref(false);
const trackEmployee = ref("");
const trackDate = ref(todayIso());
const trackSrc = computed(() => {
	if (!trackEmployee.value) return "";
	const params = new URLSearchParams();
	params.set("employee", trackEmployee.value);
	params.set("date", trackDate.value || todayIso());
	if (department.value) params.set("department", department.value);
	return `/desk/daily-attendance-dashboard?${params.toString()}`;
});

function openDaily(employee) {
	window.localStorage.setItem("daily_employee", employee);
	trackEmployee.value = employee;
	trackDate.value = selectedDate.value || todayIso();
	trackOpen.value = true;
}

function onTrackDateChange(iso) {
	if (!iso) return;
	trackDate.value = iso;
	selectedDate.value = iso;
	load(true);
}
function closeTrack() {
	trackOpen.value = false;
	trackEmployee.value = "";
}

async function load(quiet = false) {
	if (!quiet) loading.value = true;
	if (!quiet) error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_all_employees_dashboard`, {
			date: selectedDate.value || undefined,
			sheet_month_offset: sheetOffset.value,
		});
	} catch (e) {
		if (!quiet) {
			error.value = e?.message || "Could not load the dashboard";
			data.value = null;
		}
	} finally {
		if (!quiet) loading.value = false;
	}
}

let refreshTimer = null;
onMounted(() => {
	load();
	document.addEventListener("click", onDocumentClickForCal);
	sheetWrap.value?.addEventListener("keydown", onSheetKeydown);
	refreshTimer = setInterval(() => {
		if (selectedDate.value === todayIso()) load(true);
	}, 60000);
});
onUnmounted(() => {
	if (refreshTimer) clearInterval(refreshTimer);
	document.removeEventListener("click", onDocumentClickForCal);
	sheetWrap.value?.removeEventListener("keydown", onSheetKeydown);
});
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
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
	background: var(--card-bg, #fff);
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
.ae-state {
	padding: 3rem;
	text-align: center;
}
.ae-error {
	color: #b91c1c;
}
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
	grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
	gap: 0.75rem;
	margin-bottom: 1rem;
}
.ae-daily-chart-grid {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 0.9rem;
	margin-top: 0.9rem;
	align-items: stretch;
}
@media (max-width: 900px) {
	.ae-daily-chart-grid { grid-template-columns: 1fr; }
}
.ae-uniform-groups { align-items: stretch; }
.ae-uniform-groups .dsd-kpi-group { display: flex; flex-direction: column; }
.ae-uniform-groups .dsd-kpis { flex: 1; align-items: stretch; }
.ae-uniform-groups .dsd-kpi {
	height: 100%;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
}
.ae-uniform-groups .dsd-kpi-hint { margin-top: auto; }
.ae-tl-chart {
	overflow-x: auto;
	overflow-y: hidden;
	padding-bottom: 6px;
	-webkit-overflow-scrolling: touch;
}
.ae-tl-canvas {
	min-width: 920px;
	padding-right: 4px;
}
.ae-tl-rows {
	display: flex;
	flex-direction: column;
	gap: 7px;
	max-height: 348px;
	overflow-y: auto;
	overflow-x: hidden;
	padding-right: 4px;
	margin-top: 4px;
}
.ae-track-overlay {
	position: fixed;
	inset: 0;
	z-index: 1300;
	background: rgb(15 23 42 / 55%);
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 16px;
}
.ae-track-modal {
	width: min(1180px, 100%);
	height: min(860px, 94vh);
	display: flex;
	flex-direction: column;
	background: var(--card-bg, #fff);
	border-radius: 14px;
	overflow: hidden;
	box-shadow: 0 24px 64px rgb(15 23 42 / 35%);
}
.ae-track-head {
	display: flex;
	align-items: center;
	gap: 10px;
	padding: 10px 14px;
	border-bottom: 1px solid #dbeafe;
	background: var(--surface-gray-2, #f8fbff);
}
.ae-track-open {
	margin-left: auto;
	font-size: 12px;
	font-weight: 600;
	color: var(--ds-accent, #2563eb);
	text-decoration: none;
	white-space: nowrap;
}
.ae-track-close {
	border: 0;
	background: transparent;
	color: var(--ink-gray-8, #1e293b);
	font-size: 22px;
	line-height: 1;
	cursor: pointer;
	padding: 2px 6px;
}
.ae-track-body {
	flex: 1;
	min-height: 0;
	overflow-y: auto;
}
.ae-track-body .dd {
	height: 100%;
}
.ae-tl-row {
	display: grid;
	grid-template-columns: 150px 108px minmax(0, 1fr) 56px 52px;
	align-items: center;
	gap: 8px;
	min-width: 0;
}
.ae-tl-name {
	width: 150px;
	flex: none;
	font-size: 12px;
	font-weight: 600;
	color: var(--ink-gray-8, #1e293b);
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}
.ae-tl-track {
	--tl-cell: #f8fbff;
	--tl-grid: #e5e7eb;
	position: relative;
	flex: none;
	width: 100%;
	min-width: 0;
	height: 32px;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 7px;
	background: repeating-linear-gradient(
		to right,
		var(--tl-cell) 0,
		var(--tl-cell) calc(12.5% - 1px),
		var(--tl-grid) calc(12.5% - 1px),
		var(--tl-grid) 12.5%
	);
}
[data-theme="dark"] .ae-tl-track {
	--tl-cell: rgb(148 163 184 / 0.07);
	--tl-grid: rgb(148 163 184 / 0.30);
}
.ae-tl-seg {
	position: absolute;
	top: 7px;
	height: 17px;
	border-radius: 8px;
	background: #10b981;
	overflow: hidden;
}
.ae-tl-seg.open {
	background: repeating-linear-gradient(45deg, #a7f3d0 0 6px, #d1fae5 6px 12px);
	border: 1px dashed #059669;
}
.ae-tl-shift-band {
	position: absolute;
	top: 4px;
	height: 23px;
	border-radius: 6px;
	pointer-events: none;
}
.ae-tl-band-core {
	background: rgb(59 130 246 / 18%);
	border: 1px solid rgb(59 130 246 / 45%);
}
.ae-tl-band-grace-start,
.ae-tl-band-grace-end {
	background: repeating-linear-gradient(45deg, rgb(245 158 11 / 35%) 0 5px, rgb(245 158 11 / 18%) 5px 10px);
	border: 1px dashed rgb(217 119 6 / 55%);
}
.ae-tl-overtime-band {
	position: absolute;
	top: 4px;
	height: 23px;
	border-radius: 6px;
	pointer-events: none;
	background: repeating-linear-gradient(45deg, rgb(139 92 246 / 45%) 0 5px, rgb(139 92 246 / 25%) 5px 10px);
	border: 1px solid rgb(124 58 237 / 55%);
}
.ae-tl-shift {
	flex: none;
	width: 108px;
	margin-left: 0;
	font-size: 10px;
	font-weight: 600;
	color: var(--ds-accent, #2563eb);
	white-space: nowrap;
	font-variant-numeric: tabular-nums;
}
.ae-tl-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 1rem;
	flex-wrap: wrap;
	margin-bottom: 0.5rem;
}
.ae-tl-legend {
	display: inline-flex;
	align-items: center;
	gap: 12px;
	flex-wrap: wrap;
	font-size: 10px;
	font-weight: 600;
	color: var(--ink-gray-6, #64748b);
}
.ae-tl-legend span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
.ae-tl-legend i {
	display: inline-block;
	width: 14px;
	height: 8px;
	border-radius: 4px;
}
.ae-lg-seg { background: #10b981; }
.ae-lg-open { background: repeating-linear-gradient(45deg, #a7f3d0 0 4px, #d1fae5 4px 8px); border: 1px dashed #059669; }
.ae-lg-shift { background: rgb(59 130 246 / 18%); border: 1px solid rgb(59 130 246 / 45%); }
.ae-lg-grace { background: repeating-linear-gradient(45deg, rgb(245 158 11 / 35%) 0 4px, rgb(245 158 11 / 18%) 4px 8px); border: 1px dashed rgb(217 119 6 / 55%); }
.ae-lg-ot { background: repeating-linear-gradient(45deg, rgb(139 92 246 / 45%) 0 4px, rgb(139 92 246 / 25%) 4px 8px); border: 1px solid rgb(124 58 237 / 55%); }
.ae-tl-now {
	position: absolute;
	top: -3px;
	bottom: -3px;
	width: 2px;
	background: #dc2626;
	opacity: 0.75;
	pointer-events: none;
}
.ae-tl-shift-edge {
	position: absolute;
	top: 2px;
	width: 2px;
	height: 22px;
	background: #2563eb;
	border-radius: 2px;
	opacity: 0.85;
	pointer-events: none;
}
.ae-tl-shift-edge.end { background: #7c3aed; }
.ae-tl-edge {
	position: absolute;
	top: -15px;
	font-size: 9px;
	font-weight: 700;
	color: #065f46;
	white-space: nowrap;
	font-variant-numeric: tabular-nums;
	pointer-events: none;
}
.ae-tl-edge { transform: translateX(-20%); max-width: 120px; overflow: hidden; text-overflow: ellipsis; }
.ae-tl-rows { padding-top: 14px; }
.ae-tl-axis-line { height: 1px; background: var(--surface-gray-3, #e5e7eb); }
.ae-tl-seg-label {
	position: absolute;
	inset: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 9px;
	font-weight: 700;
	font-style: normal;
	color: #064e3b;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
	pointer-events: none;
	font-variant-numeric: tabular-nums;
}
.ae-tl-outside {
	flex: none;
	width: 56px;
	text-align: center;
	overflow: hidden;
	text-overflow: ellipsis;
	font-size: 10px;
	font-weight: 700;
	color: #047857;
	white-space: nowrap;
	font-variant-numeric: tabular-nums;
}
.ae-tl-row-total {
	flex: none;
	min-width: 52px;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	background: var(--surface-gray-2, #f8fbff);
	border-radius: 8px;
	padding: 3px 7px;
	text-align: right;
	font-size: 12px;
	color: var(--ink-gray-8, #1e293b);
	white-space: nowrap;
	font-variant-numeric: tabular-nums;
}
.ae-tl-dot {
	position: absolute;
	top: 50%;
	width: 9px;
	height: 9px;
	border-radius: 50%;
	transform: translate(-50%, -50%);
	border: 2px solid #fff;
	box-shadow: 0 1px 3px rgb(0 0 0 / 22%);
}
.ae-tl-dot.in { background: #059669; }
.ae-tl-dot.out { background: #dc2626; }
.ae-tl-axis {
	display: flex;
	justify-content: space-between;
	margin-left: 274px;
	margin-right: 116px;
	font-size: 10px;
	color: var(--ink-gray-4, #94a3b8);
}
.ae-leave-list {
	display: flex;
	flex-direction: column;
}
.ae-leave-row {
	display: flex;
	align-items: center;
	gap: 0.6rem;
	padding: 0.5rem 0.25rem;
	border-bottom: 1px solid var(--outline-gray-2, #e5e7eb);
	cursor: pointer;
	font-size: 12px;
}
.ae-leave-row:last-child { border-bottom: 0; }
.ae-leave-row:hover { background: var(--surface-gray-2, #f8fbff); }
.ae-leave-row .dsd-muted { flex: 1; }
.ae-sheet-wrap {
	overflow-x: auto;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	border-radius: 10px;
	background: var(--card-bg, #fff);
	outline: none;
	user-select: none;
}
.ae-sheet-wrap:focus { box-shadow: 0 0 0 3px rgb(37 99 235 / 12%); }
.ae-sheet-row { cursor: pointer; }
.ae-sheet th,
.ae-sheet td { transition: background-color 140ms ease, color 140ms ease, box-shadow 140ms ease; }
.ae-sheet-row:hover td,
.ae-sheet-row:hover th.ae-sheet-name { filter: brightness(0.985); }
.ae-sheet-row.selected td,
.ae-sheet-row.selected th.ae-sheet-name {
	box-shadow: inset 0 0 0 9999px rgb(96 165 250 / 10%);
}
.ae-sheet-row.selected th.ae-sheet-name {
	background: #e0f2fe;
	color: #075985;
}
.ae-sheet td.col-hover,
.ae-sheet thead th.col-hover {
	box-shadow: inset 0 0 0 9999px rgb(96 165 250 / 7%);
}
.ae-sheet td.col-selected,
.ae-sheet thead th.col-selected {
	box-shadow: inset 0 0 0 9999px rgb(96 165 250 / 14%);
}
.ae-sheet thead th.col-selected {
	background: #bae6fd;
	color: #0c4a6e;
	font-weight: 700;
}
.ae-sheet td.intersection {
	box-shadow:
		inset 0 0 0 9999px rgb(56 189 248 / 22%),
		inset 0 0 0 2px rgb(56 189 248 / 75%);
	font-weight: 800;
}
.ae-sheet {
	border-collapse: collapse;
	width: 100%;
	font-size: 10px;
}
.ae-sheet th,
.ae-sheet td {
	border: 1px solid #eef2ff;
	padding: 3px 4px;
	text-align: center;
	white-space: nowrap;
}
.ae-sheet thead th {
	background: var(--surface-gray-2, #f8fbff);
	color: var(--ink-gray-6, #64748b);
	font-weight: 600;
}
.ae-sheet .ae-sheet-name {
	position: sticky;
	left: 0;
	background: var(--card-bg, #fff);
	text-align: left;
	font-weight: 600;
	color: var(--ink-gray-8, #1e293b);
	min-width: 132px;
	z-index: 1;
}
.ae-cell-present { background: #dcfce7; color: #166534; font-weight: 600; }
.ae-cell-leave { background: #fee2e2; color: #991b1b; font-weight: 600; }
.ae-cell-half { background: rgb(59 130 246 / 0.18); color: var(--ds-accent, #2563eb); font-weight: 600; }
.ae-cell-compoff { background: #fef9c3; color: #854d0e; font-weight: 600; }
.ae-cell-absent { background: #f1f5f9; color: var(--ink-gray-6, #64748b); }
.ae-cell-off { background: var(--surface-gray-2, #f8fbff); color: var(--ink-gray-4, #94a3b8); }
.ae-cell-none { background: var(--card-bg, #fff); color: var(--ink-gray-4, #94a3b8); }
.ae-sheet-legend {
	display: flex;
	gap: 14px;
	flex-wrap: wrap;
	margin-top: 8px;
	font-size: 11px;
	color: var(--ink-gray-6, #64748b);
}
.ae-sheet-legend i {
	display: inline-block;
	width: 12px;
	height: 12px;
	border-radius: 3px;
	margin-right: 5px;
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	vertical-align: -2px;
}
.ae-sheet-nav {
	margin-left: auto;
	display: inline-flex;
	align-items: center;
	gap: 8px;
	white-space: nowrap;
}
.ae-sheet-nav b {
	display: inline-block;
	min-width: 124px;
	text-align: center;
	font-size: 12px;
	color: var(--ink-gray-8, #1e293b);
	white-space: nowrap;
}
.ae-plain-arrow {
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
.ae-plain-arrow:hover { color: var(--ds-accent, #2563eb); background: transparent; }
.ae-reset-link {
	border: 0;
	background: transparent;
	color: var(--ds-accent, #2563eb);
	font-size: 11px;
	font-weight: 600;
	cursor: pointer;
	padding: 2px 4px;
	min-width: 64px;
	text-align: center;
}
.ae-nav-hidden { visibility: hidden; }
.ae-date-nav {
	margin-left: auto;
	display: inline-flex;
	align-items: center;
	gap: 8px;
	white-space: nowrap;
}
.ae-date-input {
	padding: 4px 8px;
	font-size: 12px;
	line-height: 1.4;
}
.ae-cal-wrap { position: relative; }
.ae-date-btn { white-space: nowrap; }
.ae-cal-pop {
	position: fixed;
	z-index: 1200;
	width: 288px;
	padding: 10px;
	background: var(--card-bg, #fff);
	border: 1px solid #dbeafe;
	border-radius: 12px;
	box-shadow: 0 12px 32px rgb(15 23 42 / 18%);
}
.ae-cal-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 8px;
}
.ae-cal-weekdays,
.ae-cal-grid {
	display: grid;
	grid-template-columns: repeat(7, minmax(0, 1fr));
	gap: 4px;
}
.ae-cal-weekdays span {
	text-align: center;
	font-size: 10px;
	font-weight: 700;
	color: var(--ink-gray-6, #64748b);
	text-transform: uppercase;
}
.ae-cal-day {
	border: 0;
	background: transparent;
	color: var(--ink-gray-8, #1e293b);
	font-size: 12px;
	line-height: 1;
	padding: 7px 0;
	border-radius: 8px;
	cursor: pointer;
}
.ae-cal-day:hover:not(:disabled) { background: rgb(59 130 246 / 0.10); }
.ae-cal-day.empty { visibility: hidden; cursor: default; }
.ae-cal-day.selected { background: #2563eb; color: #fff; font-weight: 700; }
.ae-cal-day.today:not(.selected) { box-shadow: inset 0 0 0 1px #2563eb; color: var(--ds-accent, #2563eb); font-weight: 700; }
.ae-cal-day.future,
.ae-cal-day:disabled { color: var(--ink-gray-4, #94a3b8); cursor: default; }
.ae-plain-arrow:disabled {
	color: var(--ink-gray-4, #94a3b8);
	cursor: default;
	pointer-events: none;
}
@media (max-width: 900px) {
	.ae-tl-canvas { min-width: 860px; }
	.ae-tl-rows { max-height: 300px; }
}
@media (max-width: 768px) {
	.ae {
		padding: 0.75rem;
	}
	.ae-hero-icon {
		width: 76px !important;
		height: 76px !important;
		font-size: 24px;
	}
	.ae-visual-grid {
		grid-template-columns: 1fr;
	}
	.dsd-filters .dsd-select {
		width: 100% !important;
	}
}

/* Dark mode: sheet crosshair headers + status cell tints */
[data-theme="dark"] .ae-sheet-row.selected th.ae-sheet-name { background: rgb(56 189 248 / 0.25); color: #e0f2fe; }
[data-theme="dark"] .ae-sheet thead th.col-selected { background: rgb(56 189 248 / 0.28); color: #e0f2fe; }
[data-theme="dark"] .ae-cell-present { background: rgb(16 185 129 / 0.18); color: #6ee7b7; }
[data-theme="dark"] .ae-cell-leave { background: rgb(239 68 68 / 0.18); color: #fca5a5; }
[data-theme="dark"] .ae-cell-half { background: rgb(59 130 246 / 0.18); color: #93c5fd; }
[data-theme="dark"] .ae-cell-compoff { background: rgb(245 158 11 / 0.18); color: #fcd34d; }
[data-theme="dark"] .ae-cell-absent { background: rgb(100 116 139 / 0.25); color: #94a3b8; }


/* Dark mode: open-segment stripes + emerald timeline labels */
[data-theme="dark"] .ae-tl-seg.open { background: repeating-linear-gradient(45deg, rgb(16 185 129 / 0.35) 0 6px, rgb(16 185 129 / 0.18) 6px 12px); border-color: #34d399; }
[data-theme="dark"] .ae-lg-open { background: repeating-linear-gradient(45deg, rgb(16 185 129 / 0.35) 0 4px, rgb(16 185 129 / 0.18) 4px 8px); border-color: #34d399; }
[data-theme="dark"] .ae-tl-seg-label { color: #ecfdf5; }
[data-theme="dark"] .ae-tl-edge { color: #34d399; }
[data-theme="dark"] .ae-tl-outside { color: #34d399; }
</style>
