<template>
	<div class="drv">
		<header class="drv-header">
			<div>
				<h1 class="drv-title">Employee Analytics</h1>
				<p class="drv-subtitle">
					Attendance, leave, overtime and performance insights for the employee
				</p>
				
			</div>
			<div class="dsd-filters">
				<label class="dsd-label" for="drv-employee">Employee</label>
				<select id="drv-employee" v-model="selectedEmployee" class="dsd-select dsd-employee">
					<option v-if="!employeeOptions.length" value="" disabled>Select an employee</option>
					<option v-for="opt in employeeOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
				</select>
				<div class="dsd-cal-picker">
					<button ref="calBtn" class="dsd-btn" title="Pick year and month" @click="toggleCalendar">
						◫ {{ monthLabel }} · {{ selectedYear }}
					</button>
					<div
						v-if="calendarOpen"
						class="dsd-cal-pop"
						:style="{ top: calPos.top + 'px', left: calPos.left + 'px' }"
						@click.stop
					>
						<div class="dsd-cal-pop-head">
							<button class="dsd-btn dsd-btn-ghost" title="Previous year" @click="stepYear(-1)">‹</button>
							<b>{{ selectedYear }}</b>
							<button class="dsd-btn dsd-btn-ghost" title="Next year" @click="stepYear(1)">›</button>
						</div>
						<div class="dsd-cal-pop-grid">
							<button
								v-for="m in monthOptions.slice(1)"
								:key="m.value"
								class="dsd-cal-pop-month"
								:class="{ active: selectedMonth === m.value }"
								@click="pickMonth(m.value)"
							>
								{{ m.label.slice(0, 3) }}
							</button>
						</div>
						<button class="dsd-btn dsd-btn-ghost" style="width: 100%" @click="pickMonth('0')">Full Year</button>
					</div>
				</div>
				<button
					class="dsd-btn dsd-btn-icon"
					:disabled="loading"
					title="Refresh"
					aria-label="Refresh"
					@click="load"
				>
					<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
						<path
							d="M13.5 8a5.5 5.5 0 1 1-1.61-3.89M13.5 2v3.5H10"
							fill="none"
							stroke="currentColor"
							stroke-width="1.5"
							stroke-linecap="round"
							stroke-linejoin="round"
						/>
					</svg>
				</button>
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
						<span v-if="data.profile.company_email" class="dsd-chip" :title="`Email ${data.profile.employee_name}`">
							<a :href="`mailto:${data.profile.company_email}`" style="color: inherit; text-decoration: none">
								{{ data.profile.company_email }}
							</a>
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

			<!-- Page tabs -->
			<div class="dsd-tabs-head dsd-page-tabs">
				<div class="dsd-tabs" role="tablist">
					<button
						class="dsd-tab"
						:class="{ active: pageTab === 'analytics' }"
						role="tab"
						:aria-selected="pageTab === 'analytics'"
						@click="pageTab = 'analytics'"
					>
						Analytics Overview
					</button>
					<button
						class="dsd-tab"
						:class="{ active: pageTab === 'today' }"
						role="tab"
						:aria-selected="pageTab === 'today'"
						@click="pageTab = 'today'"
					>
						Today's Overview
					</button>
					<button
						class="dsd-tab"
						:class="{ active: pageTab === 'details' }"
						role="tab"
						:aria-selected="pageTab === 'details'"
						@click="pageTab = 'details'"
					>
						Employee details
					</button>
				</div>
			</div>

			<template v-if="pageTab === 'analytics'">
			<!-- All statistics -->
			<section class="dsd-section dsd-kpi-groups">
				<h2 class="dsd-section-title dsd-kpi-main-title">Key Performance Indicators</h2>
				<div v-for="group in kpiGroups" :key="group.title" class="dsd-kpi-group">
					<h4 class="dsd-kpi-group-title">{{ group.title }}</h4>
					<div class="dsd-kpis">
						<component
							:is="kpi.href ? 'a' : 'div'"
							v-for="kpi in group.items"
							:key="kpi.label"
							:href="kpi.href"
							class="dsd-kpi"
							:class="{ 'dsd-kpi-clickable': kpi.href || kpi.action }"
							:title="kpi.href || kpi.action ? 'Click to view records' : ''"
							@click="!kpi.href && kpi.action && kpi.action()"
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
							<div class="dsd-kpi-value" :style="{ color: kpi.color }">
								{{ kpi.value }}
							</div>
							<div class="dsd-kpi-hint">{{ kpi.hint }}</div>
						</component>
					</div>
				</div>
			</section>

			<!-- Quick links -->
			<section class="dsd-quick-row">
				<span class="dsd-quick-label">Quick Links:</span>
				<div class="dsd-nav-links">
					<button
						class="dsd-badge dsd-badge-blue dsd-nav-link dsd-nav-action"
						title="Create a manual attendance request"
						@click="newManualRequest"
					>
						Request Manual Attendance
					</button>
					<a
						v-for="record in recordLinks"
						:key="record.label"
						:href="record.href"
						class="dsd-badge dsd-badge-blue dsd-nav-link"
						:title="record.title"
					>
						{{ record.label }}
					</a>
				</div>
			</section>

			<!-- Visual analytics -->
			<div class="dsd-visual-grid">
				<section class="dsd-panel dsd-overview-panel">
					<h3 class="dsd-panel-title">Attendance Overview</h3>
					<div class="dsd-donut-row">
						<div class="dsd-donut">
							<svg class="dsd-donut-svg" viewBox="0 0 128 128" role="img" aria-label="Attendance Overview">
								<circle cx="64" cy="64" r="52" fill="none" stroke="#e5e7eb" stroke-width="22" />
								<circle
									v-for="seg in donutSegments"
									:key="seg.label"
									cx="64"
									cy="64"
									r="52"
									fill="none"
									:stroke="seg.color"
									stroke-width="22"
									:stroke-dasharray="`${seg.length} ${seg.circumference}`"
									:stroke-dashoffset="-seg.offset"
									transform="rotate(-90 64 64)"
									class="dsd-donut-seg"
									:title="`${seg.label}: ${seg.value} days — click to view`"
									@click="drillStatus(seg.label)"
								/>
							</svg>
							<div class="dsd-donut-hole">
								<b>{{ mixTotal }}</b><span>days</span>
							</div>
						</div>
						<div class="dsd-ov-legend">
							<div
								v-for="part in attendanceMix"
								:key="part.label"
								class="dsd-ov-row"
								:title="`View ${part.label} records`"
								@click="drillStatus(part.label)"
							>
								<i class="dsd-ov-dot" :style="{ background: part.color }"></i>
								<span class="dsd-ov-name">{{ part.label }}</span>
								<span class="dsd-ov-pct">{{ part.pct }}%</span>
								<b class="dsd-ov-count">{{ part.value }}</b>
								<div class="dsd-ov-track"><i :style="{ width: part.pct + '%', background: part.color }"></i></div>
							</div>
						</div>
					</div>
				</section>

				<section class="dsd-panel dsd-monthly-panel">
					<div class="dsd-monthly-head">
						<h3 class="dsd-panel-title">Monthly Overview</h3>
						<div class="dsd-chart-switch" role="tablist" aria-label="Chart type">
							<button
								:class="{ active: monthlyChart === 'bars' }"
								:aria-pressed="monthlyChart === 'bars'"
								@click="monthlyChart = 'bars'"
							>
								Bars
							</button>
							<button
								:class="{ active: monthlyChart === 'line' }"
								:aria-pressed="monthlyChart === 'line'"
								@click="monthlyChart = 'line'"
							>
								Line
							</button>
						</div>
					</div>
					<div v-if="monthlyChart === 'bars'" class="dsd-stack dsd-stack-fill">
						<div
							v-for="m in monthlyStacks"
							:key="m.label"
							class="dsd-stack-col"
							:title="m.title + ' — click for month details'"
							@click="drillMonth(m.month, m.label)"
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
					<div v-else class="dsd-line-chart">
						<div class="dsd-line-plot">
							<svg viewBox="0 0 120 100" preserveAspectRatio="none" role="img" aria-label="Monthly attendance trend">
								<line
									v-for="gy in [20, 40, 60, 80]"
									:key="'grid-' + gy"
									x1="0"
									x2="120"
									:y1="gy"
									:y2="gy"
									stroke="#e5e7eb"
									stroke-width="0.5"
									vector-effect="non-scaling-stroke"
								/>
								<polygon :points="presentAreaPoints" fill="rgb(16 185 129 / 10%)" />
								<polyline
									v-for="series in monthlyLineSeries"
									:key="series.label"
									:points="series.points"
									fill="none"
									:stroke="series.color"
									stroke-width="1.8"
									stroke-linejoin="round"
									stroke-linecap="round"
									vector-effect="non-scaling-stroke"
								/>
								<rect
									v-for="(m, i) in monthlyStacks"
									:key="'hit-' + i"
									:x="i * 10"
									y="0"
									width="10"
									height="100"
									fill="transparent"
									class="dsd-line-hit"
									@click="drillMonth(m.month, m.label)"
								>
									<title>{{ m.title + " — click for month details" }}</title>
								</rect>
							</svg>
							<span
								v-for="dot in lineDots"
								:key="dot.key"
								class="dsd-line-dot"
								:style="{ left: dot.x + '%', top: dot.y + '%', borderColor: dot.color }"
								:title="dot.title"
							></span>
						</div>
						<div class="dsd-line-labels">
							<span v-for="m in monthlyStacks" :key="'lbl-' + m.label">{{ m.short }}</span>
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
					<div v-if="data.leaves.length">
						<div class="dsd-gauge-wrap">
							<svg class="dsd-gauge" viewBox="0 0 120 70" role="img" :aria-label="`${leaveUsedPct}% leave used`">
								<path d="M10 60 A50 50 0 0 1 110 60" fill="none" stroke="#e5e7eb" stroke-width="10" stroke-linecap="round" />
								<path
									d="M10 60 A50 50 0 0 1 110 60"
									fill="none"
									:stroke="leaveGaugeColor"
									stroke-width="10"
									stroke-linecap="round"
									:stroke-dasharray="`${leaveGaugeDash} 157.08`"
								/>
								<text x="60" y="50" text-anchor="middle" class="dsd-gauge-value">{{ leaveUsedPct }}%</text>
								<text x="60" y="63" text-anchor="middle" class="dsd-gauge-label">{{ leaveTotalTaken }}/{{ leaveTotalAllocated }} used</text>
							</svg>
						</div>
						<div class="dsd-kpis dsd-leave-kpis">
							<div
								v-for="l in leaveMix"
								:key="l.leave_type"
								class="dsd-kpi dsd-kpi-clickable"
								:title="`View ${l.leave_type} records`"
								@click="drillLeaveType(l.leave_type)"
							>
								<div class="dsd-kpi-label"><i class="dsd-leave-dot" :style="{ background: l.color }"></i>{{ l.leave_type }}</div>
								<div class="dsd-kpi-value" :style="{ color: l.color }">{{ l.balance }} left</div>
								<div class="dsd-kpi-hint">{{ l.taken }} used / {{ l.allocated }} allocated</div>
							</div>
						</div>
					</div>
					<div v-else class="dsd-empty">No leave allocation found.</div>
				</section>
			</div>

			<!-- Calendar -->
			<section class="dsd-section dsd-calendar-section">
				<div class="dsd-section-head">
					<h2 class="dsd-section-title">Attendance calendar</h2>
					<div class="dsd-legend">
						<span v-for="item in legend" :key="item.label" class="dsd-legend-item">
							<i :class="['dsd-swatch', item.class]"></i>{{ item.label }}
						</span>
					</div>
				</div>
				<div class="dsd-months" :class="{ 'dsd-has-selection': Number(selectedMonth) }">
					<div
						v-for="month in months"
						:key="month.label"
						class="dsd-panel dsd-month"
						:class="{ 'dsd-month-active': month.active }"
						:title="'Select ' + month.label"
						@click="selectMonth(month.month)"
					>
						<h3 class="dsd-month-name">{{ month.label }}</h3>
						<div class="dsd-cal">
							<div v-for="(day, di) in weekdays" :key="di" class="dsd-cal-wd">{{ day }}</div>
							<div
								v-for="(cell, index) in month.cells"
								:key="index"
								:class="['dsd-day', cell.class, { clickable: cell.name }]"
								:title="cell.title"
								@click.stop="openCell(cell)"
							>
								<span v-if="cell.day">{{ cell.day }}</span>
							</div>
						</div>
						<div class="dsd-month-counts">
							<span v-for="c in month.counts" :key="c.label" :title="c.label">
								<i :style="{ background: c.color }"></i>
								<em>{{ c.short }}</em>
								<b>{{ c.value }}</b>
							</span>
						</div>
					</div>
				</div>
			</section>


			</template>

			<template v-else-if="pageTab === 'today'">
				<section class="dsd-panel dsd-today-panel">
					<div class="dsd-today-head">
						<div>
							<h2 class="dsd-panel-title" style="margin: 0">{{ dayOverview.date === todayIso() ? "Today" : "Day Overview" }}</h2>
							<p class="dsd-today-date">{{ formatDate(dayOverview.date) }}</p>
						</div>
						<span
							class="dsd-badge"
							:class="dayOverview.status ? 'dsd-badge-green' : 'dsd-badge-gray'"
						>
							{{ dayOverview.status || "Not marked" }}
						</span>
					</div>
					<div class="drv-day-nav">
						<button class="drv-reset-link" :class="{ 'drv-nav-hidden': dayDate !== todayIso() }" @click="goToToday">Today</button>
						<button class="drv-plain-arrow" title="Previous day" @click="shiftDayDate(-1)">‹</button>
						<div class="drv-cal-wrap">
							<button ref="dayDateBtn" class="dsd-btn" title="Pick date" @click.stop="toggleDayCalendar">◫ {{ formatDate(dayDate) }}</button>
							<div v-if="dayCalOpen" class="drv-cal-pop" :style="{ top: dayCalPos.top + 'px', left: dayCalPos.left + 'px' }" @click.stop>
								<div class="drv-cal-head">
									<button class="dsd-btn dsd-btn-ghost" title="Previous month" @click="stepDayCalMonth(-1)">‹</button>
									<b>{{ dayCalMonthLabel }}</b>
									<button class="dsd-btn dsd-btn-ghost" title="Next month" :disabled="dayCalMonth >= todayIso().slice(0, 7)" @click="stepDayCalMonth(1)">›</button>
								</div>
								<div class="drv-cal-weekdays">
									<span v-for="wd in ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']" :key="wd">{{ wd }}</span>
								</div>
								<div class="drv-cal-grid">
									<button v-for="cell in dayCalCells" :key="cell.iso || 'x' + cell.offset" class="drv-cal-day" :class="{ empty: !cell.iso, selected: cell.iso === dayDate, today: cell.iso === todayIso(), future: cell.iso && cell.iso > todayIso() }" :disabled="!cell.iso || cell.iso > todayIso()" @click="pickDayDate(cell.iso)">{{ cell.day }}</button>
								</div>
								<button class="dsd-btn dsd-btn-ghost" style="width: 100%; margin-top: 6px" @click="pickDayDate(todayIso())">Today</button>
							</div>
						</div>
						<button class="drv-plain-arrow" title="Next day" :disabled="dayDate >= todayIso()" @click="shiftDayDate(1)">›</button>
					</div>
					<div v-if="dayLoading" class="dsd-muted" style="margin: 0.5rem 0">Loading day…</div>
					<div v-else-if="dayError" class="drv-error" style="margin: 0.5rem 0">{{ dayError }}</div>
					<template v-else>
						<div class="dsd-today-grid">
							<div class="dsd-today-stat"><span>Check in</span><b>{{ dayOverview.in_time || "—" }}</b></div>
							<div class="dsd-today-stat"><span>Check out</span><b>{{ dayOverview.out_time || "—" }}</b></div>
							<div class="dsd-today-stat"><span>Worked</span><b>{{ workedLabel(dayOverview.worked_mins) }}</b></div>
							<div class="dsd-today-stat"><span>Sessions</span><b>{{ dayOverview.sessions ?? 0 }}</b></div>
							<div class="dsd-today-stat"><span>Out time</span><b>{{ dayOverview.out_mins ? dayOverview.out_mins + 'm' : '—' }}</b></div>
							<div class="dsd-today-stat"><span>Punches</span><b>{{ dayOverview.punches ?? 0 }}</b></div>
							<div class="dsd-today-stat dsd-today-shift"><span>Shift</span><b>{{ dayOverview.shift?.start ? dayOverview.shift.start + ' – ' + dayOverview.shift.end : '—' }}</b></div>
						</div>
						<div v-if="dayTimelineRows.length" style="margin-top: 1rem">
							<h3 class="dsd-panel-title">Timeline — IN → OUT</h3>
							<div class="drv-tl-chart">
								<div class="drv-tl-axis"><span>00:00</span><span>03:00</span><span>06:00</span><span>09:00</span><span>12:00</span><span>15:00</span><span>18:00</span><span>21:00</span><span>24:00</span></div>
								<div class="drv-tl-track">
									<i v-for="(seg, i) in dayTimelineRows" :key="'s' + i" class="drv-tl-seg" :class="{ open: seg.pending }" :style="{ left: seg.fromPct + '%', width: seg.widthPct + '%' }" :title="seg.title"></i>
									<b v-for="(p, i) in dayPunches" :key="'p' + i" class="drv-tl-dot" :class="p.type === 'IN' ? 'in' : 'out'" :style="{ left: p.pct + '%' }" :title="p.title"></b>
								</div>
							</div>
							<div class="drv-session-list">
								<div v-for="(s, i) in dayOverview.sessions_list || []" :key="i" class="drv-session-row">
									<span class="drv-sess-label">Session {{ i + 1 }}</span>
									<span class="drv-pair-pill drv-pair-in">IN {{ shortTime(s.in_time) }}</span>
									<span class="drv-pair-arrows"><i>→</i><i>←</i></span>
									<span class="drv-pair-pill drv-pair-out">OUT {{ s.out_time ? shortTime(s.out_time) : '—' }}</span>
									<b>{{ s.pending ? 'Pending checkout' : workedLabel(s.worked_mins) + ' worked' }}</b>
								</div>
							</div>
						</div>
						<div v-else class="dsd-empty">No check-in / check-out punches on {{ formatDate(dayOverview.date) }}.</div>
						<div v-if="dayOverview.punches_list?.length" class="drv-punch-table-wrap">
							<h3 class="dsd-panel-title">Detailed punches</h3>
							<table class="drv-punch-table">
								<thead><tr><th>#</th><th>Time</th><th>Type</th><th>Status</th></tr></thead>
								<tbody>
									<tr v-for="(row, i) in dayOverview.punches_list" :key="i">
										<td>{{ i + 1 }}</td><td>{{ row.time }}</td>
										<td><span class="dsd-punch" :class="'dsd-punch-' + row.type.toLowerCase()">{{ row.type }}</span></td>
										<td>{{ row.type === 'IN' ? 'Checked in' : 'Checked out' }}</td>
									</tr>
								</tbody>
							</table>
						</div>
						<div class="dsd-today-flags">
							<span v-if="dayOverview.late" class="dsd-badge dsd-badge-amber">Late arrival</span>
							<span v-if="dayOverview.early" class="dsd-badge dsd-badge-red">Early exit</span>
							<span v-if="dayOverview.leave_type" class="dsd-badge dsd-badge-blue">{{ dayOverview.leave_type }}</span>
							<span v-if="!dayOverview.late && !dayOverview.early && !dayOverview.leave_type && dayOverview.punches" class="dsd-badge dsd-badge-gray">No exceptions</span>
						</div>
					</template>
				</section>
			</template>

			<template v-else>
			<section id="employee-details" class="dsd-detail-grid">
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
					<div class="dsd-detail-row">
						<span class="dsd-detail-label">Attached</span>
						<span
							class="dsd-detail-value"
							style="cursor: pointer"
							title="Open employee documents"
							@click="openDoc('Employee', data.profile.name)"
						>
							{{ documentSummary.present }} / {{ documentSummary.required }}
						</span>
					</div>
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

			</template>

		</template>

		<!-- In-page drill-down popup (no navigation) -->
		<div v-if="drill" class="dsd-modal-backdrop" @click.self="drill = null">
			<div class="dsd-modal" role="dialog" aria-modal="true" :aria-label="drill.title">
				<div class="dsd-modal-head">
					<div>
						<h3>{{ drill.title }}</h3>
						<p v-if="drill.subtitle">{{ drill.subtitle }}</p>
					</div>
					<button class="dsd-btn dsd-btn-icon" title="Close" @click="drill = null">✕</button>
				</div>
				<div class="dsd-modal-body">
					<div v-if="drill.rows.length" class="dsd-modal-table">
						<div class="dsd-modal-thead">
							<span>Date</span><span>Status</span><span>In</span><span>Out</span><span>Hours</span><span>Details</span>
						</div>
						<div v-for="row in drill.rows" :key="row.key" class="dsd-modal-row">
							<span>{{ row.date }}</span>
							<span><i class="dsd-modal-dot" :style="{ background: row.color }"></i>{{ row.status }}</span>
							<span>{{ row.in_time || '—' }}</span>
							<span>{{ row.out_time || '—' }}</span>
							<span>{{ row.hours ? row.hours + 'h' : '—' }}</span>
							<span>{{ row.note }}</span>
						</div>
					</div>
					<div v-else class="dsd-empty">No records for this selection.</div>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
// Custom-only report: no frappe-ui components.

const API = "ds_hrms_changes.api.employee_drone_view";

const employees = ref([]);
const years = ref([]);
const selectedEmployee = ref(null);
const selectedYear = ref(String(new Date().getFullYear()));
const selectedMonth = ref("0");
const data = ref(null);
const calendarOpen = ref(false);
const calBtn = ref(null);
const calPos = ref({ top: 0, left: 0 });
const loading = ref(false);
const error = ref("");
const drill = ref(null);
const pageTab = ref("analytics");

// Today's Overview: its own day filter (independent of the year/month filter above).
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
const dayDate = ref(todayIso());
const dayOverview = ref({});
const dayLoading = ref(false);
const dayError = ref("");
const dayDateBtn = ref(null);
const dayCalOpen = ref(false);
const dayCalPos = ref({ top: 0, left: 0 });
const dayCalMonth = ref(todayIso().slice(0, 7)); // YYYY-MM
const dayCalMonthLabel = computed(() => {
	const [y, m] = dayCalMonth.value.split("-").map(Number);
	return new Date(y, m - 1, 1).toLocaleDateString("en", { month: "long", year: "numeric" });
});
const dayCalCells = computed(() => {
	const [y, m] = dayCalMonth.value.split("-").map(Number);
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
function toMinsOf(value) {
	const d = new Date(String(value).replace(" ", "T"));
	if (isNaN(d)) return 0;
	return d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
}
const dayPunches = computed(() =>
	(dayOverview.value?.punches_list || []).map((p) => ({
		...p,
		pct: (toMinsOf(`${dayOverview.value.date} ${p.time}`) / 1440) * 100,
		title: `${p.time} ${p.type === "IN" ? "Checked in" : "Checked out"}`,
	}))
);
const dayTimelineRows = computed(() => {
	const sessions = dayOverview.value?.sessions_list || [];
	const isSelToday = dayOverview.value?.date === todayIso();
	const now = new Date();
	const nowMins = now.getHours() * 60 + now.getMinutes();
	const lastMins = (dayOverview.value?.punches_list || []).length
		? Math.max(
				...dayOverview.value.punches_list.map((p) =>
					toMinsOf(`${dayOverview.value.date} ${p.time}`)
				)
			)
		: 0;
	const openEnd = Math.min(1440, Math.max(lastMins, isSelToday ? nowMins : 0));
	return sessions.map((s) => {
		const from = toMinsOf(s.in_time);
		const end = s.out_time ? toMinsOf(s.out_time) : openEnd;
		return {
			pending: !!s.pending,
			fromPct: (from / 1440) * 100,
			widthPct: Math.max(0.6, ((end - from) / 1440) * 100),
			title: s.pending
				? `${shortTime(s.in_time)} – still in`
				: `${shortTime(s.in_time)} – ${shortTime(s.out_time)}`,
		};
	});
});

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

const recordLinks = computed(() => {
	const emp = data.value?.profile?.name;
	if (!emp) return [];
	return [
		{ label: "Employee Check-Ins", href: listUrl("Employee Checkin", { employee: emp }), title: "Your check-in / check-out logs" },
		{ label: "Leave Applications", href: listUrl("Leave Application", { employee: emp }), title: "Apply or review leave" },
		{ label: "Salary Slips", href: listUrl("Salary Slip", { employee: emp }), title: "Your salary slips" },
		{ label: "Manual Attendance Requests", href: listUrl("Manual Attendance CheckIn Request", { employee: emp }), title: "Create or track manual attendance requests" },
		{ label: "Overtime Requests", href: listUrl("Overtime Request", { employee: emp }), title: "Add a reason or track overtime" },
		{ label: "Attendance", href: listUrl("Attendance", { employee: emp }), title: "Your attendance records" },
		{ label: "KRA", href: listUrl("KRA", {}), title: "Key Result Areas" },
	];
});

function toggleCalendar() {
	calendarOpen.value = !calendarOpen.value;
	if (calendarOpen.value && calBtn.value) {
		const rect = calBtn.value.getBoundingClientRect();
		const width = 230;
		calPos.value = {
			top: Math.round(rect.bottom + 6),
			left: Math.round(Math.min(rect.left, window.innerWidth - width - 12)),
		};
	}
}

function pickMonth(value) {
	selectedMonth.value = value;
	calendarOpen.value = false;
}

function stepYear(delta) {
	const next = Number(selectedYear.value) + delta;
	if (next < 2000 || next > 2100) return;
	selectedYear.value = String(next);
}

function selectMonth(month) {
	selectedMonth.value = Number(selectedMonth.value) === month ? "0" : String(month);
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
	{ label: "Late arrival", class: "dsd-swatch-late" },
	{ label: "Early exit", class: "dsd-swatch-early" },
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
			label: "Present days", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M8.5 12.5l2.5 2.5 5-5",
			value: k.present ?? 0,
			hint: "including WFH",
			color: "#0f9d58",
			action: () => drillStatus("Present", true),
		},
		{
			label: "Absent days", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M15 9l-6 6M9 9l6 6",
			value: k.absent ?? 0,
			hint: "marked for the period",
			color: "#dc2626",
			action: () => drillStatus("Absent", true),
		},
		{
			label: "Half days", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 2v20",
			value: k.half_day ?? 0,
			hint: "marked for the period",
			color: "#b7791f",
			action: () => drillStatus("Half Day", true),
		},
		{
			label: "On leave", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2",
			value: k.on_leave ?? 0,
			hint: "marked for the period",
			color: "#2563eb",
			action: () => drillStatus("On Leave", true),
		},
		{
			label: "Late entries", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2",
			value: k.late_entries ?? 0,
			hint: "check-in punches",
			color: "#b45309",
			action: () => drillFlag("late", "Late entries"),
		},
		{
			label: "Early exits", icon: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9",
			value: k.early_exits ?? 0,
			hint: "check-out punches",
			color: "#7c3aed",
			action: () => drillFlag("early", "Early exits"),
		},
		{
			label: "Avg in time", icon: "M12 2v8M8 6l4 4 4-4M2 18h2M20 18h2M4.93 10.93l1.41 1.41M19.07 10.93l-1.41 1.41M22 22H2M16 18a4 4 0 0 0-8 0",
			value: k.avg_in_time || "—",
			hint: "check-in average",
			color: "#374151",
		},
		{
			label: "Avg out time", icon: "M12 10V2M16 6l-4 4-4-4M2 18h2M20 18h2M4.93 10.93l1.41 1.41M19.07 10.93l-1.41 1.41M22 22H2M16 18a4 4 0 0 0-8 0",
			value: k.avg_out_time || "—",
			hint: "check-out average",
			color: "#374151",
		},
		{
			label: "Total hours", icon: "M10 2h4M12 14l3-3M12 22a8 8 0 1 0 0-16 8 8 0 0 0 0 16",
			value: k.total_hours ?? 0,
			hint: "logged this period",
			color: "#0f766e",
		},
		{
			label: "Attendance %", icon: "M19 5 5 19M6.5 9a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M17.5 20a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5",
			value: `${k.attendance_rate ?? 0}%`,
			hint: "worked / working days",
			color: "#1d4ed8",
		},
		{
			label: "Avg hours", icon: "M12 14l4-4M3.34 19a10 10 0 1 1 17.32 0",
			value: k.avg_hours ?? 0,
			hint: "per marked day",
			color: "#7c3aed",
		},
		{
			label: "Marked days", icon: "M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2M9 16l2 2 4-4",
			value: k.marked_days ?? 0,
			hint: "attendance marked",
			color: "#0f766e",
		},
		{
			label: "Monthly", icon: "M22 12h-6l-2 3h-4l-2-3H2M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11",
			value: data.value?.manual_requests?.remaining ?? 0,
			hint: `${data.value?.manual_requests?.used ?? 0} used of ${data.value?.manual_requests?.limit ?? 0}`,
			color: "#b45309",
			action: () => openList("Manual Attendance CheckIn Request", { employee: emp }), href: listUrl("Manual Attendance CheckIn Request", { employee: emp }),
		},
		{
			label: "Requests", icon: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5M12 7v5l4 2",
			value: data.value?.manual_requests?.total_all_time ?? 0,
			hint: "all time",
			color: "#7c3aed",
			action: () => openList("Manual Attendance CheckIn Request", { employee: emp }), href: listUrl("Manual Attendance CheckIn Request", { employee: emp }),
		},
		{
			label: "Rejected", icon: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M4.9 4.9l14.2 14.2",
			value: `${data.value?.overtime?.not_justified_minutes ?? 0}m`,
			hint: "not justified this month",
			color: "#b91c1c",
		},
		{
			label: "Overtime", icon: "M5 22h14M5 2h14M17 22v-4.17a2 2 0 0 0-.59-1.42L12 12l-4.41 4.41A2 2 0 0 0 7 17.83V22M7 2v4.17a2 2 0 0 0 .59 1.42L12 12l4.41-4.41A2 2 0 0 0 17 6.17V2",
			value: `${data.value?.overtime?.total_minutes ?? 0}m`,
			hint: "this month",
			color: "#0369a1",
		},
	];
});

const kpiGroups = computed(() => {
	const titles = ["Attendance", "Timing", "Hours", "Manual Requests & Overtime"];
	return titles.map((title, index) => ({
		title,
		items: kpis.value.slice(index * 4, index * 4 + 4),
	}));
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
const DONUT_CIRCUMFERENCE = 2 * Math.PI * 52;
const donutSegments = computed(() => {
	const total = mixTotal.value || 1;
	let offset = 0;
	return attendanceMix.value.map((part) => {
		const length = (part.value / total) * DONUT_CIRCUMFERENCE;
		const seg = { ...part, length, offset, circumference: DONUT_CIRCUMFERENCE };
		offset += length;
		return seg;
	});
});

const MONTH_COUNT_TYPES = [
	{ status: "Present", short: "Present", color: "#10b981" },
	{ status: "On Leave", short: "Leave", color: "#3b82f6" },
	{ status: "Half Day", short: "Half", color: "#f59e0b" },
	{ status: "Absent", short: "Absent", color: "#ef4444" },
];

function drillEntries(entries, title, subtitle) {
	drill.value = {
		title,
		subtitle,
		rows: entries
			.slice()
			.sort((a, b) => a[0].localeCompare(b[0]))
			.map(([key, e]) => ({
				key,
				date: formatDate(key),
				status: e.status || "—",
				color: mixColors[e.status] || "#cbd5e1",
				in_time: e.in_time,
				out_time: e.out_time,
				hours: e.hours,
				note: [
					e.leave_type,
					e.description,
					e.late ? "Late arrival" : "",
					e.early ? "Early exit" : "",
				].filter(Boolean).join(" · "),
			})),
	};
}

function drillStatus(status, scoped = false) {
	const source = scoped ? data.value?.month_events : data.value?.events;
	const entries = Object.entries(source || {}).filter(([, e]) => e.status === status);
	drillEntries(entries, status, `${data.value?.profile?.employee_name || ""} · ${monthLabel.value} · ${selectedYear.value}`);
}

function drillMonth(monthNumber, monthName) {
	const prefix = `${selectedYear.value}-${String(monthNumber).padStart(2, "0")}`;
	const entries = Object.entries(data.value?.events || {}).filter(([key]) => key.startsWith(prefix));
	drillEntries(entries, `${monthName} ${selectedYear.value}`, "Attendance records for this month");
}

function drillLeaveType(leaveType) {
	const entries = Object.entries(data.value?.events || {}).filter(([, e]) => e.leave_type === leaveType);
	drillEntries(entries, leaveType, `${data.value?.profile?.employee_name || ""} · ${selectedYear.value}`);
}

function drillFlag(flag, label) {
	const entries = Object.entries(data.value?.month_events || {}).filter(([, e]) => Boolean(e[flag]));
	drillEntries(entries, label, `${data.value?.profile?.employee_name || ""} · ${monthLabel.value} · ${selectedYear.value}`);
}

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

const LEAVE_COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#14b8a6", "#ec4899", "#84cc16"];
const leaveMix = computed(() =>
	(data.value?.leaves || []).map((l, i) => ({ ...l, color: LEAVE_COLORS[i % LEAVE_COLORS.length] }))
);
const leaveTotalRemaining = computed(() =>
	leaveMix.value.reduce((sum, l) => sum + (l.balance || 0), 0)
);
const leaveTotalAllocated = computed(() =>
	(data.value?.leaves || []).reduce((sum, l) => sum + (l.allocated || 0), 0)
);
const leaveTotalTaken = computed(() =>
	(data.value?.leaves || []).reduce((sum, l) => sum + (l.taken || 0), 0)
);
const leaveUsedPct = computed(() =>
	leaveTotalAllocated.value ? Math.min(100, Math.round((leaveTotalTaken.value / leaveTotalAllocated.value) * 100)) : 0
);
// Half-circle arc length for r=50 is ~157.08; dash the used share of it.
const leaveGaugeDash = computed(() => ((leaveUsedPct.value / 100) * 157.08).toFixed(2));
const leaveGaugeColor = computed(() =>
	leaveUsedPct.value >= 90 ? "#ef4444" : leaveUsedPct.value >= 60 ? "#f59e0b" : "#10b981"
);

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

const monthlyChart = ref("line");
const monthlyLineSeries = computed(() =>
	[
		{ label: "Present", color: "#10b981", key: "presentPct" },
		{ label: "On leave", color: "#3b82f6", key: "leavePct" },
		{ label: "Half day", color: "#f59e0b", key: "halfPct" },
		{ label: "Absent", color: "#ef4444", key: "absentPct" },
	].map((series) => ({
		...series,
		points: monthlyStacks.value
			.map((m, i) => `${i * 10 + 5},${100 - (m[series.key] || 0)}`)
			.join(" "),
	}))
);
const presentAreaPoints = computed(() => {
	const line = monthlyLineSeries.value[0]?.points || "";
	return line ? `5,100 ${line} 115,100` : "";
});
const lineDots = computed(() =>
	monthlyLineSeries.value.flatMap((series) =>
		monthlyStacks.value.map((m, i) => ({
			key: `${series.label}-${i}`,
			x: ((i * 10 + 5) / 120) * 100,
			y: 100 - (m[series.key] || 0),
			color: series.color,
			title: `${m.label}: ${series.label} ${m[series.key] || 0}%`,
		}))
	)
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
		const prefix = `${year}-${String(monthIndex + 1).padStart(2, "0")}-`;
		const monthEvents = Object.entries(data.value.events || {}).filter(([key]) => key.startsWith(prefix));
		// Every type is always listed, with 0 when the month has none.
		const counts = MONTH_COUNT_TYPES.map((t) => ({
			...t,
			value: monthEvents.filter(([, e]) => e.status === t.status).length,
		}));
		counts.push({
			label: "Late arrival",
			short: "Late",
			value: monthEvents.filter(([, e]) => e.late).length,
			color: "#f59e0b",
		});
		counts.push({
			label: "Early exit",
			short: "Early",
			value: monthEvents.filter(([, e]) => e.early).length,
			color: "#8b5cf6",
		});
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
				class: [
					statusClass(event?.status || "none"),
					event?.late ? "dsd-flag-late" : "",
					event?.early ? "dsd-flag-early" : "",
				].filter(Boolean).join(" "),
				title: dayTitle(key, event),
				late: Boolean(event?.late),
				early: Boolean(event?.early),
				name: event?.name,
				doctype: event?.doctype,
			});
		}
		// Six week rows for every month, so all calendars are the same height.
		while (cells.length < 42) cells.push({ empty: true, class: "drv-empty-day" });
		return {
			label: first.toLocaleDateString(lang, { month: "short" }),
			month: monthIndex + 1,
			active: Number(selectedMonth.value) === monthIndex + 1,
			cells,
			counts,
		};
	});
});

function shortTime(value) {
	return value ? String(value).slice(11, 16) : "—";
}

function workedLabel(mins) {
	const m = Number(mins || 0);
	return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`;
}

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

function openDoc(doctype, name) {
	if (name && window.frappe) window.frappe.set_route("Form", doctype, name);
}

function openCell(cell) {
	if (!cell.key) return;
	const event = data.value?.events?.[cell.key];
	if (!event) return;
	drillEntries([[cell.key, event]], event.status, formatDate(cell.key));
}

function newManualRequest() {
	if (!data.value?.profile?.name) return;
	window.frappe?.new_doc("Manual Attendance CheckIn Request", {
		employee: data.value.profile.name,
	});
}

async function loadDay() {
	if (!selectedEmployee.value) return;
	dayLoading.value = true;
	dayError.value = "";
	try {
		dayOverview.value = await window.frappe.xcall(`${API}.get_employee_day_timeline`, {
			employee: selectedEmployee.value,
			date: dayDate.value,
		});
	} catch (e) {
		dayError.value = e?.message || "Could not load the day";
		dayOverview.value = {};
	} finally {
		dayLoading.value = false;
	}
}

function toggleDayCalendar() {
	if (dayCalOpen.value) {
		dayCalOpen.value = false;
		return;
	}
	dayCalMonth.value = dayDate.value.slice(0, 7);
	const rect = dayDateBtn.value?.getBoundingClientRect();
	if (rect) {
		const width = 288;
		dayCalPos.value = {
			top: rect.bottom + 6,
			left: Math.max(8, Math.min(rect.right - width, window.innerWidth - width - 8)),
		};
	}
	dayCalOpen.value = true;
}
function closeDayCalendar() {
	dayCalOpen.value = false;
}
function onDocumentClickForDayCal() {
	if (dayCalOpen.value) closeDayCalendar();
}
function stepDayCalMonth(delta) {
	const [y, m] = dayCalMonth.value.split("-").map(Number);
	const idx = y * 12 + (m - 1) + delta;
	const next = `${Math.floor(idx / 12)}-${String((idx % 12) + 1).padStart(2, "0")}`;
	if (next > todayIso().slice(0, 7)) return;
	dayCalMonth.value = next;
}
function pickDayDate(iso) {
	if (!iso || iso > todayIso()) return;
	dayCalOpen.value = false;
	if (iso === dayDate.value) return;
	dayDate.value = iso;
	loadDay();
}
function shiftDayDate(delta) {
	const d = new Date(`${dayDate.value}T00:00:00`);
	if (isNaN(d)) return;
	d.setDate(d.getDate() + delta);
	const iso = toIso(d);
	if (iso > todayIso() || iso === dayDate.value) return;
	dayDate.value = iso;
	loadDay();
}
function goToToday() {
	if (dayDate.value === todayIso()) return;
	dayDate.value = todayIso();
	loadDay();
}

async function load() {
	if (!selectedEmployee.value || !selectedYear.value) return;
	loading.value = true;
	error.value = "";
	try {
		data.value = await window.frappe.xcall(`${API}.get_drone_view`, {
			employee: selectedEmployee.value,
			year: Number(selectedYear.value),
			month: Number(selectedMonth.value),
		});
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
		data.value = null;
	} finally {
		loading.value = false;
	}
}

onMounted(async () => {
	window.addEventListener("keydown", (e) => {
		if (e.key === "Escape") {
			drill.value = null;
			closeDayCalendar();
		}
	});
	document.addEventListener("click", onDocumentClickForDayCal);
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
		await loadDay();
	} catch (e) {
		error.value = e?.message || "Could not load the dashboard";
	}
});

onUnmounted(() => {
	document.removeEventListener("click", onDocumentClickForDayCal);
});

watch([selectedEmployee, selectedYear, selectedMonth], load);
watch(selectedEmployee, loadDay);
</script>

<style src="../dashboard-ui.css"></style>
<style scoped>
.drv-day-nav {
	display: inline-flex;
	align-items: center;
	gap: 8px;
	white-space: nowrap;
	margin-bottom: 0.75rem;
}
.drv-cal-wrap { position: relative; }
.drv-plain-arrow {
	border: 0;
	background: transparent;
	color: #2563eb;
	font-size: 20px;
	font-weight: 700;
	line-height: 1;
	padding: 2px 5px;
	cursor: pointer;
}
.drv-plain-arrow:hover { color: #1d4ed8; background: transparent; }
.drv-plain-arrow:disabled {
	color: #cbd5e1;
	cursor: default;
	pointer-events: none;
}
.drv-reset-link {
	border: 0;
	background: transparent;
	color: #2563eb;
	font-size: 11px;
	font-weight: 600;
	cursor: pointer;
	padding: 2px 4px;
	min-width: 40px;
	text-align: center;
}
.drv-nav-hidden { visibility: hidden; }
.drv-cal-pop {
	position: fixed;
	z-index: 1200;
	width: 288px;
	padding: 10px;
	background: #fff;
	border: 1px solid #dbeafe;
	border-radius: 12px;
	box-shadow: 0 12px 32px rgb(15 23 42 / 18%);
}
.drv-cal-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 8px;
}
.drv-cal-weekdays,
.drv-cal-grid {
	display: grid;
	grid-template-columns: repeat(7, minmax(0, 1fr));
	gap: 4px;
}
.drv-cal-weekdays span {
	text-align: center;
	font-size: 10px;
	font-weight: 700;
	color: #64748b;
	text-transform: uppercase;
}
.drv-cal-day {
	border: 0;
	background: transparent;
	color: #1e293b;
	font-size: 12px;
	line-height: 1;
	padding: 7px 0;
	border-radius: 8px;
	cursor: pointer;
}
.drv-cal-day:hover:not(:disabled) { background: #eff6ff; }
.drv-cal-day.empty { visibility: hidden; cursor: default; }
.drv-cal-day.selected { background: #2563eb; color: #fff; font-weight: 700; }
.drv-cal-day.today:not(.selected) { box-shadow: inset 0 0 0 1px #2563eb; color: #1d4ed8; font-weight: 700; }
.drv-cal-day.future,
.drv-cal-day:disabled { color: #cbd5e1; cursor: default; }
.drv-tl-chart { margin-top: 0.5rem; }
.drv-tl-axis {
	display: flex;
	justify-content: space-between;
	font-size: 10px;
	color: #94a3b8;
	margin-bottom: 4px;
}
.drv-tl-track {
	position: relative;
	height: 34px;
	border: 1px solid #eef2ff;
	border-radius: 9px;
	background: repeating-linear-gradient(
		to right,
		#f8fbff 0,
		#f8fbff calc(12.5% - 1px),
		#e5e7eb calc(12.5% - 1px),
		#e5e7eb 12.5%
	);
	margin-bottom: 0.6rem;
}
.drv-tl-seg {
	position: absolute;
	top: 8px;
	height: 16px;
	border-radius: 9px;
	background: #10b981;
}
.drv-tl-seg.open {
	background: repeating-linear-gradient(45deg, #a7f3d0 0 6px, #d1fae5 6px 12px);
	border: 1px dashed #059669;
}
.drv-tl-dot {
	position: absolute;
	top: 50%;
	width: 10px;
	height: 10px;
	border-radius: 50%;
	transform: translate(-50%, -50%);
	border: 2px solid #fff;
	box-shadow: 0 1px 3px rgb(0 0 0 / 22%);
}
.drv-tl-dot.in { background: #059669; }
.drv-tl-dot.out { background: #dc2626; }
.drv-session-list {
	display: flex;
	flex-direction: column;
	gap: 6px;
}
.drv-session-row {
	display: flex;
	align-items: center;
	gap: 8px;
	flex-wrap: wrap;
	font-size: 12px;
	font-variant-numeric: tabular-nums;
}
.drv-sess-label {
	font-size: 10px;
	font-weight: 700;
	text-transform: uppercase;
	letter-spacing: 0.05em;
	color: #64748b;
	min-width: 64px;
}
.drv-pair-pill {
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
.drv-pair-in { color: #166534; border-color: #bbf7d0; background: #f0fdf4; }
.drv-pair-out { color: #991b1b; border-color: #fecaca; background: #fef2f2; }
.drv-pair-arrows {
	display: flex;
	flex-direction: column;
	align-items: center;
	line-height: 0.95;
	font-size: 10px;
	font-weight: 700;
	color: #3b82f6;
	font-style: normal;
}
.drv-punch-table-wrap { margin-top: 1rem; overflow-x: auto; }
.drv-punch-table {
	border-collapse: collapse;
	width: 100%;
	font-size: 12px;
}
.drv-punch-table th,
.drv-punch-table td {
	border: 1px solid #eef2ff;
	padding: 6px 8px;
	text-align: left;
	white-space: nowrap;
}
.drv-punch-table thead th {
	background: #f8fbff;
	color: #475569;
	font-weight: 600;
}
.dsd-today-panel { max-width: 980px; }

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
