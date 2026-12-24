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

		<template v-else-if="data">
			<!-- Profile banner -->
			<section class="dd-banner">
				<div class="dd-banner-art" aria-hidden="true"></div>
				<div class="dd-banner-photo">
					<img
						v-if="bannerEmployee?.image"
						:src="bannerEmployee.image"
						:alt="bannerEmployee.employee_name"
					/>
					<span v-else>{{ initials(bannerEmployee?.employee_name) }}</span>
				</div>
				<div class="dd-banner-info">
					<div class="dsd-hero-eyebrow">DAILY ATTENDANCE</div>
					<h2 class="dsd-hero-name">{{ bannerEmployee?.employee_name || "All Employees" }}</h2>
					<div class="dsd-hero-role">
						{{ formatDate(data.date) }} · attendance snapshot across {{ data.kpis?.total_employees ?? 0 }} employees
					</div>
				</div>
			</section>

			<!-- Daily attendance KPIs -->
			<section class="dd-kpi-grid">
				<div
					v-for="kpi in dailyKpis"
					:key="kpi.label"
					class="dsd-kpi dd-kpi"
				>
					<div class="dsd-kpi-label">
						<span class="dd-kpi-dot" :style="{ background: kpi.color }"></span>
						{{ kpi.label }}
					</div>
					<div class="dsd-kpi-value" :style="{ color: kpi.color }">{{ kpi.value }}</div>
					<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
				</div>
			</section>
		</template>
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

const dailyKpis = computed(() => {
	const k = data.value?.kpis || {};
	return [
		{ label: "Total employees", value: k.total_employees ?? 0, hint: "active", color: "#374151" },
		{ label: "Present", value: k.present ?? 0, hint: "including live punches", color: "#0f9d58" },
		{ label: "Absent", value: k.absent ?? 0, hint: "marked absent", color: "#dc2626" },
		{ label: "On leave", value: k.on_leave ?? 0, hint: "approved / marked", color: "#2563eb" },
		{ label: "Half day", value: k.half_day ?? 0, hint: "marked", color: "#b7791f" },
		{ label: "Late entries", value: k.late_entries ?? 0, hint: "live + marked", color: "#b45309" },
		{ label: "Early exits", value: k.early_exits ?? 0, hint: "marked", color: "#7c3aed" },
		{ label: "Checked in", value: k.checked_in ?? 0, hint: "has IN punch", color: "#0f766e" },
		{ label: "Currently in", value: k.currently_in ?? 0, hint: "IN without OUT", color: "#1d4ed8" },
		{ label: "Avg hours", value: `${k.avg_working_hours ?? 0}h`, hint: "working hours", color: "#0369a1" },
	];
});

function formatDate(value) {
	if (!value) return "—";
	const [y, m, d] = String(value).split(" ")[0].split("-").map(Number);
	return `${d} ${new Date(y, m - 1, 1).toLocaleDateString("en", { month: "short" })} ${y}`;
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
	display: flex;
	align-items: center;
	gap: 1.1rem;
	padding: 1.35rem 1.5rem;
	border-radius: 14px;
	overflow: hidden;
	background: linear-gradient(115deg, #0d9488, #2563eb 65%, #6366f1);
	color: #fff;
	box-shadow: 0 8px 24px rgb(15 23 42 / 10%);
	margin-bottom: 1.25rem;
}
.dd-banner-art {
	position: absolute;
	inset: 0;
	pointer-events: none;
	background:
		radial-gradient(circle at 88% 20%, rgb(255 255 255 / 22%) 0 16%, transparent 16.5%),
		radial-gradient(circle at 75% 95%, rgb(255 255 255 / 14%) 0 22%, transparent 22.5%);
}
.dd-banner-photo {
	position: relative;
	width: 74px;
	height: 74px;
	border-radius: 50%;
	border: 3px solid rgb(255 255 255 / 75%);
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
.dd-banner-info { position: relative; min-width: 0; }
.dd-banner-info .dsd-hero-eyebrow { color: rgb(255 255 255 / 80%); }
.dd-banner-info .dsd-hero-name { color: #fff; }
.dd-banner-info .dsd-hero-role { color: rgb(255 255 255 / 85%); }

.dd-kpi-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
	gap: 0.6rem;
}
.dd-kpi { padding: 0.75rem 0.9rem; }
.dd-kpi .dsd-kpi-label { display: flex; align-items: center; gap: 6px; }
.dd-kpi-dot {
	display: inline-block;
	width: 7px;
	height: 7px;
	border-radius: 50%;
	flex: 0 0 auto;
}
.dd-kpi .dsd-kpi-value { font-size: 22px; }

@media (max-width: 768px) {
	.dd { padding: 0.75rem; }
	.dd-header { margin: -0.75rem 0 1rem; padding-top: 0.75rem; }
	.dd-banner { padding: 1rem; gap: 0.85rem; }
	.dd-banner-photo { width: 56px; height: 56px; font-size: 17px; }
	.dd-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
