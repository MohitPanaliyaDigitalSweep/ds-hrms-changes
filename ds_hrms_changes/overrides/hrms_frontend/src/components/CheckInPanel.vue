<template>
	<div class="flex flex-col bg-white rounded w-full py-6 px-4 border-none">
		<h2 class="text-lg font-bold text-gray-900">
			{{ __("Hey, {0} 👋", [employee?.data?.first_name]) }}
		</h2>

		<div class="font-medium text-sm text-gray-500 mt-1.5" v-if="lastLog?.time">
				<span>{{ __("Last {0} was at {1}", [__(lastLogType), formatTimestamp(lastLog.time)]) }}</span>
				<span class="whitespace-pre"> &middot; </span>
				<router-link :to="{ name: 'EmployeeCheckinListView' }" v-slot="{ navigate }">
					<span @click="navigate" class="underline">{{ __("View List") }}</span>
				</router-link>
			</div>
			<div
				v-if="hasTimeToday"
				class="flex flex-col gap-1 rounded-lg bg-gray-50 px-3 py-2.5 mt-3"
			>
				<div class="flex items-center justify-between">
					<span class="text-sm text-gray-600">
						<template v-if="isCheckedIn">
							{{ __("Checked in at {0}", [checkInTimeDisplay]) }}
						</template>
						<template v-else>
							{{ __("Checked out at {0}", [checkOutTimeDisplay]) }}
						</template>
					</span>
					<span class="text-base font-semibold text-gray-900 tabular-nums">
						{{ elapsedTimer }}
					</span>
				</div>
				<div class="text-xs text-gray-500">
					{{ __("Total time today: {0}", [humanElapsed]) }}
				</div>
			</div>
		<div class="font-medium text-sm text-gray-500 mt-1.5">
			{{ dayjs().format("ddd, D MMMM, YYYY") }}
		</div>
	</div>


</template>

<script setup>
import { createListResource } from "frappe-ui"
import { computed, inject, ref, watch, onMounted, onBeforeUnmount } from "vue"

import { formatTimestamp } from "@/utils/formatters"

const DOCTYPE = "Employee Checkin"

const socket = inject("$socket")
const employee = inject("$employee")
const dayjs = inject("$dayjs")
const __ = inject("$translate")
const checkins = createListResource({
	doctype: DOCTYPE,
	fields: ["name", "employee", "employee_name", "log_type", "time", "device_id"],
	filters: {
		employee: employee.data.name,
	},
	orderBy: "time desc",
	pageLength: 100,
})
checkins.reload()

const lastLog = computed(() => {
	if (!checkins.data?.length) return null
	return checkins.data[0]
})

const lastLogType = computed(() => {
	return lastLog?.value?.log_type === "IN" ? "check-in" : "check-out"
})

const now = ref(dayjs())
let timerId = null

// Depend on ticking `now` so the list re-filters at midnight: after a
// forgotten check-out, yesterday's open IN must not keep the timer running.
const todayLogs = computed(() => {
	const today = now.value.format("YYYY-MM-DD")
	return (checkins.data || [])
		.filter((log) => dayjs(log.time).format("YYYY-MM-DD") === today)
		.sort((a, b) => dayjs(a.time).valueOf() - dayjs(b.time).valueOf())
})

// the day's running total is the sum of all completed IN -> OUT sessions,
// plus the live time since the latest check-in if the user is still in
const checkInLog = computed(() => {
	const logs = todayLogs.value
	if (!logs.length) return null
	const latestLog = logs[logs.length - 1]
	return latestLog.log_type === "IN" ? latestLog : null
})

const isCheckedIn = computed(() => Boolean(checkInLog.value))
const hasTimeToday = computed(() => todayLogs.value.length > 0)

const checkInTimeDisplay = computed(() => {
	return checkInLog.value ? dayjs(checkInLog.value.time).format("HH:mm:ss") : ""
})

const checkOutTimeDisplay = computed(() => {
	const logs = todayLogs.value
	return logs.length ? dayjs(logs[logs.length - 1].time).format("HH:mm:ss") : ""
})

const totalMsToday = computed(() => {
	let total = 0
	let checkedInAt = null

	for (const log of todayLogs.value) {
		const time = dayjs(log.time).valueOf()
		if (log.log_type === "IN") {
			if (checkedInAt === null) checkedInAt = time
		} else if (checkedInAt !== null) {
			total += time - checkedInAt
			checkedInAt = null
		}
	}

	if (checkedInAt !== null) {
		total += Math.max(0, now.value.valueOf() - checkedInAt)
	}

	return total
})

const elapsedTimer = computed(() => {
	const seconds = Math.floor(totalMsToday.value / 1000)
	const hours = String(Math.floor(seconds / 3600)).padStart(2, "0")
	const minutes = String(Math.floor((seconds % 3600) / 60)).padStart(2, "0")
	const secs = String(seconds % 60).padStart(2, "0")
	return `${hours}:${minutes}:${secs}`
})

const humanElapsed = computed(() => {
	const minutes = Math.floor(totalMsToday.value / 60000)
	const hours = Math.floor(minutes / 60)
	const mins = minutes % 60
	const parts = []
	if (hours) parts.push(`${hours} ${hours === 1 ? __("hour") : __("hours")}`)
	if (mins) parts.push(`${mins} ${mins === 1 ? __("minute") : __("minutes")}`)
	return parts.length ? parts.join(" ") : __("Less than a minute")
})

function startTimer() {
	if (timerId) return
	now.value = dayjs()
	timerId = setInterval(() => {
		now.value = dayjs()
	}, 1000)
}

function stopTimer() {
	if (timerId) clearInterval(timerId)
	timerId = null
}

watch(isCheckedIn, (checkedIn) => (checkedIn ? startTimer() : stopTimer()), { immediate: true })

function handleVisibilityChange() {
	if (document.visibilityState === "visible") {
		now.value = dayjs()
		checkins.reload()
	}
}

onMounted(() => {
	document.addEventListener("visibilitychange", handleVisibilityChange)
	socket.emit("doctype_subscribe", DOCTYPE)
	socket.on("list_update", (data) => {
		if (data.doctype == DOCTYPE) {
			checkins.reload()
		}
	})
})

onBeforeUnmount(() => {
	document.removeEventListener("visibilitychange", handleVisibilityChange)
	stopTimer()
	socket.emit("doctype_unsubscribe", DOCTYPE)
	socket.off("list_update")
})
</script>
