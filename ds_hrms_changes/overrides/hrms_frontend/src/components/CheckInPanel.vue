<template>
	<div class="flex flex-col bg-white rounded w-full py-6 px-4 border-none">
		<h2 class="text-lg font-bold text-gray-900">
			{{ __("Hey, {0} 👋", [employee?.data?.first_name]) }}
		</h2>

		<template v-if="settings.data?.allow_employee_checkin_from_mobile_app">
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
		</template>

		<div v-else class="font-medium text-sm text-gray-500 mt-1.5">
			{{ dayjs().format("ddd, D MMMM, YYYY") }}
		</div>
	</div>

	<ion-modal
		v-if="settings.data?.allow_employee_checkin_from_mobile_app"
		ref="modal"
		trigger="open-checkin-modal"
		:initial-breakpoint="1"
		:breakpoints="[0, 1]"
	>
		<div class="h-120 w-full flex flex-col items-center justify-center gap-5 p-4 mb-5">
			<div class="flex flex-col gap-1.5 mt-2 items-center justify-center">
				<div class="font-bold text-xl">
					{{ dayjs(checkinTimestamp).format("hh:mm:ss a") }}
				</div>
				<div class="font-medium text-gray-500 text-sm">
					{{ dayjs().format("D MMM, YYYY") }}
				</div>
			</div>

			<template v-if="settings.data?.allow_geolocation_tracking">
				<span v-if="locationStatus" class="font-medium text-gray-500 text-sm">
					{{ locationStatus }}
				</span>

				<div class="rounded border-4 translate-z-0 block overflow-hidden w-full h-170">
					<iframe
						width="100%"
						height="170"
						frameborder="0"
						scrolling="no"
						marginheight="0"
						marginwidth="0"
						style="border: 0"
						:src="`https://maps.google.com/maps?q=${latitude},${longitude}&hl=en&z=15&amp;output=embed`"
					>
					</iframe>
				</div>
			</template>

			<Button :loading="checkins.insert.loading" variant="solid" class="w-full py-5 text-sm disabled:bg-gray-700" @click="submitLog(nextAction.action)">
				{{ __("Confirm {0}", [nextAction.label]) }}
			</Button>
		</div>
	</ion-modal>
</template>

<script setup>
import { createListResource, toast, FeatherIcon } from "frappe-ui"
import { computed, inject, ref, watch, onMounted, onBeforeUnmount } from "vue"
import { IonModal, modalController } from "@ionic/vue"

import { formatTimestamp } from "@/utils/formatters"
import { settings } from "@/data/settings"

const DOCTYPE = "Employee Checkin"

const socket = inject("$socket")
const employee = inject("$employee")
const dayjs = inject("$dayjs")
const __ = inject("$translate")
const checkinTimestamp = ref(null)
const latitude = ref(0)
const longitude = ref(0)
const locationStatus = ref("")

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

const nextAction = computed(() => {
	return lastLog?.value?.log_type === "IN"
		? { action: "OUT", label: __("Check Out") }
		: { action: "IN", label: __("Check In") }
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

function handleLocationSuccess(position) {
	latitude.value = position.coords.latitude
	longitude.value = position.coords.longitude

	locationStatus.value = [
		__("Latitude: {0}°", [Number(latitude.value).toFixed(5)]),
		__("Longitude: {0}°", [Number(longitude.value).toFixed(5)]),
	].join(", ")
}

function handleLocationError(error) {
	locationStatus.value = __("Unable to retrieve your location")
	if (error) locationStatus.value += `: ERROR(${error.code}): ${error.message}`
}

const fetchLocation = () => {
	if (!navigator.geolocation) {
		locationStatus.value = __("Geolocation is not supported by your current browser")
	} else {
		locationStatus.value = __("Locating...")
		navigator.geolocation.getCurrentPosition(handleLocationSuccess, handleLocationError)
	}
}

const handleEmployeeCheckin = () => {
	checkinTimestamp.value = dayjs().format("YYYY-MM-DD HH:mm:ss")

	if (settings.data?.allow_geolocation_tracking) {
		fetchLocation()
	}
}

const submitLog = (logType) => {
	const actionLabel = logType === "IN" ? __("Check-in") : __("Check-out")

	checkins.insert.submit(
		{
			employee: employee.data.name,
			log_type: logType,
			time: checkinTimestamp.value,
			latitude: latitude.value,
			longitude: longitude.value,
		},
		{
			onSuccess(data) {
				if (!data?.name) {
					toast({
						title: __("Error"),
						text: __("{0} failed!", [actionLabel]),
						icon: "alert-circle",
						position: "bottom-center",
						iconClasses: "text-red-500",
					})
					return
				}

				modalController.dismiss()
				checkins.reload()
				toast({
					title: __("Success"),
					text: __("{0} successful!", [actionLabel]),
					icon: "check-circle",
					position: "bottom-center",
					iconClasses: "text-green-500",
				})
			},
			onError(error) {
				let messages = error.messages?.length ? error.messages : [__("{0} failed!", [actionLabel])]

				for (const message of messages) {
					toast({
						title: __("Error"),
						text: message || __("{0} failed!", [actionLabel]),
						icon: "alert-circle",
						position: "bottom-center",
						iconClasses: "text-red-500",
					})
				}
			},
		}
	)
}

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
