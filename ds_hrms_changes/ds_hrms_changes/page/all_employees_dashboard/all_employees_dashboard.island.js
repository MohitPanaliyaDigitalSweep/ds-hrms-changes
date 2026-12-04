import { mountVueIsland } from "@framework/ui/island";

import Page from "./all_employees_dashboard.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
