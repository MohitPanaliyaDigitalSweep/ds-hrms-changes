// Island entry for the Employee Drone View dashboard.
// The native Dashboard "Employee Drone View" claims this island in its onload,
// so /desk/dashboard-view/Employee Drone View renders this component.
import { mountVueIsland } from "@framework/ui/island";

import Page from "./employee_drone_view.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
