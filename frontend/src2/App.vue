<template>
	<div
		class="flex w-screen bg-surface-base text-base antialiased"
		:class="capture ? 'min-h-screen' : 'h-dvh overflow-hidden'"
	>
		<!-- //// Neoffice — upstream renders its own <AppSidebar> here (in a wrapper
		     //// carrying border-r bg-surface-gray-1 max-sm:hidden). We mount
		     //// NeoCockpitInsightsSidebar instead: the shared Neoffice chrome (module
		     //// switcher, NORA, mail, notifications) must be the same on every surface,
		     //// phones included — ADR-015. The wrapper classes go too, the cockpit paints
		     //// its own frame. The native AppSidebar
		     //// is not lost: the sidebar falls back to it when the cockpit bundle cannot
		     //// load. -->
		<div v-if="!hideSidebar" class="h-full">
			<NeoCockpitInsightsSidebar />
		</div>

		<div class="flex min-w-0 flex-1 flex-col" :class="capture ? '' : 'h-full'">
			<div class="flex min-h-0 flex-1 flex-col" :class="capture ? '' : 'overflow-auto'">
				<RouterView />
			</div>
			<!-- //// Neoffice — MobileTabBar is not mounted, see the import comment below. -->
		</div>

		<template>
			<component v-for="dialog in dialogs" :is="dialog" :key="dialog.key" />
		</template>

		<UpgradeWizard v-if="session.isAuthorized && !isGuestView" />

		<ToastProvider />
	</div>
</template>

<script setup lang="ts">
import { ToastProvider, toast } from 'frappe-ui'
import { computed, ref, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
//// Neoffice — replaces `import AppSidebar from './components/AppSidebar.vue'`
//// (see the template above). AppSidebar.vue itself is untouched and still
//// imported by NeoCockpitInsightsSidebar as the fallback. MobileTabBar (the phone
//// tabs that upstream shows in place of its sidebar) is not mounted: the cockpit
//// is the phone navigation too (ADR-015). Mount it again if the cockpit loses its
//// own phone layout.
import NeoCockpitInsightsSidebar from './components/NeoCockpitInsightsSidebar.vue'
import UpgradeWizard from './upgrade/UpgradeWizard.vue'
import { dialogs } from './helpers/confirm_dialog'
import { attachRealtimeListener } from './helpers/index.ts'
import session from './session'
import { isCapture } from './dashboard/capture'

const route = useRoute()
const hideSidebar = ref(true)
watchEffect(() => {
	if (route.fullPath === '/') return
	hideSidebar.value = Boolean(route.meta.isGuestView || route.meta.hideSidebar)
})

const isGuestView = computed(() => route.meta.isGuestView || !session.isLoggedIn)
// A page the server captures as an image lays out at its full height, so the
// capture holds all of it (`dashboard/capture.ts`)
const capture = computed(() => isCapture(route.query))

const notifiers = {
	success: toast.success,
	error: toast.error,
	warning: toast.warning,
	info: toast.info,
}

attachRealtimeListener('insights_notification', (data: any) => {
	if (data.user == session.user.user_id) {
		const notify = notifiers[data.type as keyof typeof notifiers] || toast.message
		notify(data.title || data.message, {
			description: data.title ? data.message : undefined,
			duration: data.duration ? data.duration * 1000 : undefined,
		})
	}
})
</script>
