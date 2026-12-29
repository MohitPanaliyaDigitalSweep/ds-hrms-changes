<template>
	<div class="ddpage">
		<header class="ddpage-head">
			<button class="dd-back-btn" title="Back to All Employees" @click="goBack">← Back</button>
			<div class="dsd-filters">
				<div class="ae-date-nav">
					<button class="ae-reset-link" :class="{ 'ae-nav-hidden': selectedDate !== todayIso() }" @click="goToday">Today</button>
					<button class="ae-plain-arrow" title="Previous day" @click="shiftDay(-1)">‹</button>
					<div class="ae-cal-wrap">
						<button id="dd-date-btn" ref="dateBtn" class="dsd-btn ae-date-btn" title="Pick date" @click.stop="toggleDateCalendar">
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
								<button
									v-for="cell in calCells"
									:key="cell.iso || 'x' + cell.offset"
									class="ae-cal-day"
									:class="{ empty: !cell.iso, selected: cell.iso === selectedDate, today: cell.iso === todayIso(), future: cell.iso && cell.iso > todayIso() }"
									:disabled="!cell.iso || cell.iso > todayIso()"
									@click="pickDate(cell.iso)"
								>
									{{ cell.day }}
								</button>
							</div>
							<button class="dsd-btn dsd-btn-ghost" style="width: 100%; margin-top: 6px" @click="pickDate(todayIso())">Today</button>
						</div>
					</div>
					<button class="ae-plain-arrow" title="Next day" :disabled="selectedDate >= todayIso()" @click="shiftDay(1)">›</button>
				</div>
				<label class="dsd-label" for="dd-department">Department</label>
				<select id="dd-department" v-model="selectedDepartment" class="dsd-select">
					<option value="">All departments</option>
					<option v-for="dept in departmentOptions" :key="dept" :value="dept">{{ dept }}</option>
				</select>
				<label class="dsd-label" for="dd-employee">Employee</label>
				<select id="dd-employee" v-model="selectedEmployee" class="dsd-select dsd-employee">
					<option v-if="!filteredEmployeeOptions.length" value="" disabled>Select an employee</option>
					<option v-for="opt in filteredEmployeeOptions" :key="opt.name" :value="opt.name">
						{{ opt.employee_name }} ({{ opt.name }})
					</option>
				</select>
			</div>
		</header>
		<EmployeeTrackRecord :key="recordKey" :employee="selectedEmployee" :date="selectedDate" @date-change="onRecordDateChange" />
	</div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import EmployeeTrackRecord from "../all_employees_dashboard/EmployeeTrackRecord.vue";

const API = "ds_hrms_changes.api.employee_drone_view";

function todayIso() {
	const d = new Date();
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
		d.getDate()
	).padStart(2, "0")}`;
}
function toIso(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
		d.getDate()
	).padStart(2, "0")}`;
}
function readParam(name) {
	return new URLSearchParams(window.location.search).get(name) || "";
}
function initialEmployee() {
	return (
		readParam("employee") ||
		window.localStorage.getItem("daily_employee") ||
		""
	);
}
function initialDepartment() {
	return readParam("department");
}
function initialDate() {
	const value = readParam("date");
	if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return todayIso();
	return value <= todayIso() ? value : todayIso();
}

const employeeOptions = ref([]);
const selectedDepartment = ref(initialDepartment());
const departmentOptions = computed(() =>
	[...new Set(employeeOptions.value.map((o) => o.department).filter(Boolean))].sort()
);
const filteredEmployeeOptions = computed(() =>
	selectedDepartment.value
		? employeeOptions.value.filter((o) => o.department === selectedDepartment.value)
		: employeeOptions.value
);
const selectedEmployee = ref(initialEmployee());
const selectedDate = ref(initialDate());
const dateBtn = ref(null);
const dateCalOpen = ref(false);
const dateCalPos = ref({ top: 0, left: 0 });
const calMonth = ref(selectedDate.value.slice(0, 7)); // YYYY-MM

const recordKey = computed(() => `${selectedEmployee.value}|${selectedDate.value}`);

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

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
	calMonth.value = selectedDate.value.slice(0, 7);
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
function onDocumentClickForCal() {
	if (dateCalOpen.value) closeDateCalendar();
}
function stepCalMonth(delta) {
	const [y, m] = calMonth.value.split("-").map(Number);
	const idx = y * 12 + (m - 1) + delta;
	const next = `${Math.floor(idx / 12)}-${String((idx % 12) + 1).padStart(2, "0")}`;
	if (next > todayIso().slice(0, 7)) return;
	calMonth.value = next;
}
function setFilters(employee, date, depart, replace = false) {
	selectedEmployee.value = employee || "";
	selectedDate.value = date && date <= todayIso() ? date : todayIso();
	if (depart !== undefined) selectedDepartment.value = depart || "";
	try {
		window.localStorage.setItem("daily_employee", selectedEmployee.value);
	} catch (e) {}
	const params = new URLSearchParams();
	if (selectedEmployee.value) params.set("employee", selectedEmployee.value);
	if (selectedDate.value) params.set("date", selectedDate.value);
	if (selectedDepartment.value) params.set("department", selectedDepartment.value);
	const qs = params.toString();
	const url = qs ? `/desk/daily-attendance-dashboard?${qs}` : "/desk/daily-attendance-dashboard";
	if (replace) window.history.replaceState({}, "", url);
	else window.history.pushState({}, "", url);
}
function pickDate(iso) {
	if (!iso || iso > todayIso()) return;
	dateCalOpen.value = false;
	setFilters(selectedEmployee.value, iso, selectedDepartment.value);
}
function goToday() {
	setFilters(selectedEmployee.value, todayIso(), selectedDepartment.value);
}
function shiftDay(delta) {
	const d = new Date(`${selectedDate.value}T00:00:00`);
	if (isNaN(d)) return;
	d.setDate(d.getDate() + delta);
	const iso = toIso(d);
	if (iso > todayIso()) return;
	setFilters(selectedEmployee.value, iso, selectedDepartment.value);
}
function onRecordDateChange(iso) {
	if (!iso || iso === selectedDate.value) return;
	setFilters(selectedEmployee.value, iso, selectedDepartment.value);
}
function goBack() {
	const params = new URLSearchParams();
	if (selectedDate.value) params.set("date", selectedDate.value);
	if (selectedDepartment.value) params.set("department", selectedDepartment.value);
	window.location.href = `/desk/all-employees-dashboard${params.toString() ? "?" + params.toString() : ""}`;
}
watch(selectedEmployee, (value) => {
	if (value) setFilters(value, selectedDate.value, selectedDepartment.value);
});
watch(selectedDepartment, (dept) => {
	const inDept = filteredEmployeeOptions.value.some((o) => o.name === selectedEmployee.value);
	if (!inDept) {
		selectedEmployee.value = filteredEmployeeOptions.value[0]?.name || "";
		if (selectedEmployee.value) setFilters(selectedEmployee.value, selectedDate.value, dept);
		else setFilters("", selectedDate.value, dept);
	} else {
		setFilters(selectedEmployee.value, selectedDate.value, dept);
	}
});
function syncFromUrl() {
	dateCalOpen.value = false;
	selectedDepartment.value = initialDepartment();
	selectedEmployee.value = initialEmployee();
	selectedDate.value = initialDate();
	calMonth.value = selectedDate.value.slice(0, 7);
}

onMounted(async () => {
	document.addEventListener("click", onDocumentClickForCal);
	window.addEventListener("popstate", syncFromUrl);
	try {
		const options = await window.frappe.xcall(`${API}.get_employee_options`);
		employeeOptions.value = options || [];
	} catch (e) {
		employeeOptions.value = [];
	}
	if (!filteredEmployeeOptions.value.some((o) => o.name === selectedEmployee.value)) {
		selectedEmployee.value = filteredEmployeeOptions.value[0]?.name || selectedEmployee.value;
	}
	setFilters(selectedEmployee.value, selectedDate.value, selectedDepartment.value, true);
});
onUnmounted(() => {
	document.removeEventListener("click", onDocumentClickForCal);
	window.removeEventListener("popstate", syncFromUrl);
});
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.ddpage {
	height: 100%;
	display: flex;
	flex-direction: column;
	background: var(--card-bg, #fff);
}
.ddpage-head {
	position: sticky;
	top: 0;
	z-index: 40;
	display: flex;
	align-items: center;
	gap: 12px;
	flex-wrap: wrap;
	padding: 10px 14px;
	background: var(--card-bg, #fff);
	border-bottom: 1px solid var(--outline-gray-2, #e5e7eb);
}
.dd-back-btn {
	border: 1px solid var(--outline-gray-2, #e5e7eb);
	background: var(--surface-gray-2, #f8fbff);
	color: var(--ds-accent, #2563eb);
	font-size: 12px;
	font-weight: 700;
	padding: 7px 12px;
	border-radius: 9px;
	cursor: pointer;
	white-space: nowrap;
}
.dd-back-btn:hover { background: rgb(59 130 246 / 0.10); }
.ddpage-head .dsd-filters { margin-left: auto; }
.ae-date-nav {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	white-space: nowrap;
}
.ae-cal-wrap { position: relative; }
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
.ae-plain-arrow {
	border: 0;
	background: transparent;
	color: var(--ds-accent, #2563eb);
	font-size: 20px;
	font-weight: 700;
	line-height: 1;
	padding: 2px 5px;
	cursor: pointer;
}
.ae-plain-arrow:hover { color: var(--ds-accent, #2563eb); background: transparent; }
.ae-plain-arrow:disabled {
	color: var(--ink-gray-4, #94a3b8);
	cursor: default;
	pointer-events: none;
}
.ae-reset-link {
	border: 0;
	background: transparent;
	color: var(--ds-accent, #2563eb);
	font-size: 11px;
	font-weight: 600;
	cursor: pointer;
	padding: 2px 4px;
	min-width: 40px;
	text-align: center;
}
.ae-nav-hidden { visibility: hidden; }
</style>
