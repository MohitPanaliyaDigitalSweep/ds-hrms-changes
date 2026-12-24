<template>
	<div class="dd">
		<header class="dd-header">
			<h1 class="dd-title">Daily Attendance</h1>
		</header>

		<div v-if="loading && !data" class="dsd-spinner-wrap">
			<div class="dsd-spinner"></div>
			<span>Loading the day…</span>
		</div>
		<div v-else-if="error" class="dd-state dd-error">{{ error }}</div>
		<div v-else-if="!bannerEmployee" class="dd-state dd-error">No employee selected.</div>

		<!-- Individual employee daily attendance banner -->
		<section v-else class="dd-banner">
			<div class="dd-banner-art" aria-hidden="true"></div>

			<div class="dd-banner-top">
				<div class="dd-banner-photo">
					<img
						v-if="bannerEmployee.image"
						:src="bannerEmployee.image"
						:alt="bannerEmployee.employee_name"
					/>
					<span v-else>{{ initials(bannerEmployee.employee_name) }}</span>
				</div>
				<div class="dd-banner-info">
					<div class="dsd-hero-eyebrow">DAILY ATTENDANCE</div>
					<h2 class="dsd-hero-name">{{ bannerEmployee.employee_name }}</h2>
					<div class="dsd-hero-role">
						{{ formatDate(data.date) }}
						<span v-if="bannerEmployee.designation"> · {{ bannerEmployee.designation }}</span>
						<span v-if="bannerEmployee.department"> · {{ bannerEmployee.department }}</span>
					</div>
					<div class="dd-banner-flags">
						<span class="dd-banner-status" :class="statusClass(bannerEmployee.status)">
							{{ bannerEmployee.status }}
						</span>
						<span v-if="bannerEmployee.is_late" class="dd-banner-flag dd-late">Late arrival</span>
						<span v-if="bannerEmployee.early_exit" class="dd-banner-flag dd-early">Early exit</span>
						<span v-if="bannerEmployee.leave_type" class="dd-banner-flag">{{ bannerEmployee.leave_type }}</span>
					</div>
				</div>
			</div>

			<div class="dd-banner-kpis">
				<div class="dd-banner-kpi">
					<span>Check in</span>
					<b>{{ shortTime(bannerEmployee.first_check_in || bannerEmployee.in_time) }}</b>
				</div>
				<div class="dd-banner-kpi">
					<span>Check out</span>
					<b>{{ shortTime(bannerEmployee.last_check_out || bannerEmployee.out_time) }}</b>
				</div>
				<div class="dd-banner-kpi">
					<span>Worked</span>
					<b>{{ bannerEmployee.worked_mins ?? 0 }}m</b>
				</div>
				<div class="dd-banner-kpi">
					<span>Sessions</span>
					<b>{{ bannerEmployee.sessions ?? 0 }}</b>
				</div>
				<div class="dd-banner-kpi">
					<span>Out time</span>
					<b>{{ bannerEmployee.out_mins ?? 0 }}m</b>
				</div>
			</div>
		</section>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

const API = "ds_hrms_changes.api.employee_dashboards";
const data = ref(null);
const loading = ref(false);
const error = ref("");

const bannerEmployee = computed(() => {
	const empId =
		new URLSearchParams(window.location.search).get("employee") ||
		window.localStorage.getItem("daily_employee");
	const employees = data.value?.employees || [];
	return (empId && employees.find((e) => e.name === empId)) || null;
});

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
}

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
}

function statusClass(status) {
	return {
		Present: "dd-status-present",
		"Work From Home": "dd-status-present",
		"Half Day": "dd-status-half",
		"On Leave": "dd-status-leave",
		Absent: "dd-status-absent",
	}[status] || "dd-status-none";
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
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_daily_dashboard`);
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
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
	-webkit-overflow-scrolling: touch;
	padding: 1.25rem;
	color: var(--ink-gray-8, #1f2937);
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
	padding: 1.25rem 0 0.75rem;
	background: var(--surface-modal, #fff);
	box-shadow: 0 1px 0 var(--outline-gray-3, #e5e7eb);
}
.dd-title { font-size: 20px; font-weight: 700; margin: 0; }
.dd-state { padding: 3rem; text-align: center; }
.dd-error { color: #b91c1c; }

.dd-banner {
	position: relative;
	border-radius: 16px;
	overflow: hidden;
	padding: 1.5rem;
	background: linear-gradient(115deg, #0d9488, #2563eb 65%, #6366f1);
	color: #fff;
	box-shadow: 0 10px 28px rgb(15 23 42 / 12%);
}
.dd-banner-art {
	position: absolute;
	inset: 0;
	pointer-events: none;
	background:
		radial-gradient(circle at 88% 12%, rgb(255 255 255 / 22%) 0 16%, transparent 16.5%),
		radial-gradient(circle at 76% 95%, rgb(255 255 255 / 12%) 0 22%, transparent 22.5%);
}
.dd-banner-top {
	position: relative;
	display: flex;
	align-items: center;
	gap: 1.15rem;
	padding-bottom: 1.25rem;
	border-bottom: 1px solid rgb(255 255 255 / 22%);
}
.dd-banner-photo {
	width: 78px;
	height: 78px;
	border-radius: 50%;
	border: 3px solid rgb(255 255 255 / 80%);
	overflow: hidden;
	flex: 0 0 auto;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	background: rgb(255 255 255 / 20%);
	font-size: 22px;
	font-weight: 700;
}
.dd-banner-photo img {
	width: 100%;
	height: 100%;
	object-fit: cover;
}
.dd-banner-info { min-width: 0; }
.dd-banner-info .dsd-hero-eyebrow { color: rgb(255 255 255 / 80%); }
.dd-banner-info .dsd-hero-name { color: #fff; }
.dd-banner-info .dsd-hero-role { color: rgb(255 255 255 / 88%); }
.dd-banner-flags {
	display: flex;
	flex-wrap: wrap;
	gap: 6px;
	margin-top: 0.65rem;
}
.dd-banner-status,
.dd-banner-flag {
	display: inline-flex;
	align-items: center;
	padding: 2px 9px;
	border-radius: 999px;
	font-size: 10px;
	font-weight: 600;
	background: rgb(255 255 255 / 20%);
	color: #fff;
}
.dd-status-present { background: rgb(220 252 231 / 92%) !important; color: #166534 !important; }
.dd-status-half { background: rgb(254 243 199 / 92%) !important; color: #92400e !important; }
.dd-status-leave { background: rgb(219 234 254 / 92%) !important; color: #1e40af !important; }
.dd-status-absent { background: rgb(254 226 226 / 92%) !important; color: #991b1b !important; }
.dd-late { background: rgb(254 243 199 / 92%) !important; color: #92400e !important; }
.dd-early { background: rgb(237 233 254 / 92%) !important; color: #5b21b6 !important; }

.dd-banner-kpis {
	position: relative;
	display: grid;
	grid-template-columns: repeat(5, minmax(0, 1fr));
	gap: 0.65rem;
	margin-top: 1.15rem;
}
.dd-banner-kpi {
	border: 1px solid rgb(255 255 255 / 25%);
	border-radius: 10px;
	padding: 0.7rem 0.85rem;
	background: rgb(255 255 255 / 14%);
	backdrop-filter: blur(6px);
}
.dd-banner-kpi span {
	display: block;
	font-size: 9px;
	letter-spacing: 0.06em;
	text-transform: uppercase;
	color: rgb(255 255 255 / 82%);
}
.dd-banner-kpi b {
	display: block;
	margin-top: 4px;
	font-size: 19px;
	font-variant-numeric: tabular-nums;
}

@media (max-width: 900px) {
	.dd-banner-kpis { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 768px) {
	.dd { padding: 0.75rem; }
	.dd-header { margin: -0.75rem 0 1rem; padding-top: 0.75rem; }
	.dd-banner { padding: 1rem; }
	.dd-banner-top { gap: 0.85rem; }
	.dd-banner-photo { width: 58px; height: 58px; font-size: 17px; }
	.dd-banner-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
