// Island entry for the compact all-in-one HR dashboard.
import { mountVueIsland } from "@framework/ui/island";

import Page from "./employee_compact_view.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
