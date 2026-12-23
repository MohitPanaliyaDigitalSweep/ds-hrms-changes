// Island entry for the Employee Analytics page.
// Mounted by the desk at /desk/performance/employee-analytics.
import { mountVueIsland } from "@framework/ui/island";

import Page from "./employee_analytics.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
