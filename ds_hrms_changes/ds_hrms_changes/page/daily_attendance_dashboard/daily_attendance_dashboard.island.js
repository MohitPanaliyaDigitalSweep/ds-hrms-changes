import { mountVueIsland } from "@framework/ui/island";

import Page from "./daily_attendance_dashboard.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
