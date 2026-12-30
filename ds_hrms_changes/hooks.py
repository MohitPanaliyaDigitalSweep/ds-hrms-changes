app_name = "ds_hrms_changes"
app_title = "DS HRMS Changes"
app_publisher = "Digital Sweep"
app_description = "Custom changes on top of Frappe HRMS for Digital Sweep"
app_email = "dev@digital-sweep.com"
app_license = "mit"

# install-app only runs after_install (not after_migrate), so all site setup
# must run here too for a fresh installation to be complete.
after_install = ["ds_hrms_changes.setup.install_setup"]

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "ds_hrms_changes",
# 		"logo": "/assets/ds_hrms_changes/logo.png",
# 		"title": "DS HRMS Changes",
# 		"route": "/ds_hrms_changes",
# 		"has_permission": "ds_hrms_changes.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `ds_hrms_changes/dock/ds_hrms_changes/ds_hrms_changes.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# Hide the "Last synced …" caption on this app's workspace charts.
app_include_css = ["/assets/ds_hrms_changes/css/chart_subtitle.css"]
# Clear the "Last synced …" caption on this app's workspace charts
# (covers browser-cached chart docs; see public/js/chart_subtitle.js).
app_include_js = ["/assets/ds_hrms_changes/js/chart_subtitle.js"]

# include js, css files in header of web template
# web_include_css = "/assets/ds_hrms_changes/css/ds_hrms_changes.css"
# web_include_js = "/assets/ds_hrms_changes/js/ds_hrms_changes.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "ds_hrms_changes/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# Approve/Reject buttons on the stock Leave Application form, next to Submit.
doctype_js = {
	"Leave Application": "public/js/leave_application.js",
	"Manual Attendance CheckIn Request": "public/js/manual_attendance_request.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "ds_hrms_changes/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "ds_hrms_changes.utils.jinja_methods",
# 	"filters": "ds_hrms_changes.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "ds_hrms_changes.install.before_install"
# after_install = "ds_hrms_changes.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "ds_hrms_changes.uninstall.before_uninstall"
# after_uninstall = "ds_hrms_changes.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "ds_hrms_changes.utils.before_app_install"
# after_app_install = "ds_hrms_changes.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "ds_hrms_changes.utils.before_app_uninstall"
# after_app_uninstall = "ds_hrms_changes.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "ds_hrms_changes.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "ds_hrms_changes.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "ds_hrms_changes.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["ds_hrms_changes.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"ds_hrms_changes.tasks.all"
# 	],
# 	"daily": [
# 		"ds_hrms_changes.tasks.daily"
# 	],
# 	"hourly": [
# 		"ds_hrms_changes.tasks.hourly"
# 	],
# 	"weekly": [
# 		"ds_hrms_changes.tasks.weekly"
# 	],
# 	"monthly": [
# 		"ds_hrms_changes.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "ds_hrms_changes.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "ds_hrms_changes.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "ds_hrms_changes.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "ds_hrms_changes.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["ds_hrms_changes.utils.before_request"]
# after_request = ["ds_hrms_changes.utils.after_request"]

# Job Events
# ----------
# before_job = ["ds_hrms_changes.utils.before_job"]
# after_job = ["ds_hrms_changes.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"ds_hrms_changes.auth.validate"
# ]

# on_social_login = "ds_hrms_changes.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

# This app extends HRMS; upstream HRMS stays upgradeable.
required_apps = ["hrms"]

# Desk dashboards mount their islands through this override.
# Employees may only see their own requests, even when HR created the record
# for them (overtime is system-created). Controller functions enforce this in
# list queries and on documents, keyed on the request's employee, not owner.
# Four access tiers (admin / HR / manager / employee) enforced by
# ds_hrms_changes.permissions: employees see their own records, managers also
# see every descendant in the reports_to tree, HR and admins see everyone.
permission_query_conditions = {
	"User": "ds_hrms_changes.permissions.user_query",
	"Employee": "ds_hrms_changes.permissions.employee_query",
	"Employee Checkin": "ds_hrms_changes.permissions.checkin_query",
	"Attendance": "ds_hrms_changes.permissions.attendance_query",
	"Leave Application": "ds_hrms_changes.permissions.leave_query",
	"Salary Slip": "ds_hrms_changes.permissions.salary_slip_query",
	"Overtime Request": "ds_hrms_changes.permissions.overtime_query",
	"Manual Attendance CheckIn Request": "ds_hrms_changes.permissions.manual_attendance_query",
	"Leave Allocation": "ds_hrms_changes.permissions.leave_allocation_query",
	"Goal": "ds_hrms_changes.permissions.goal_query",
	"Employee Performance Record": "ds_hrms_changes.permissions.performance_record_query",
}
has_permission = {
	"User": "ds_hrms_changes.permissions.user_has_permission",
	"Employee": "ds_hrms_changes.permissions.employee_has_permission",
	"Employee Checkin": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Attendance": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Leave Application": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Salary Slip": "ds_hrms_changes.permissions.salary_slip_has_permission",
	"Overtime Request": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Manual Attendance CheckIn Request": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Leave Allocation": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Goal": "ds_hrms_changes.permissions._employee_doc_has_permission",
	"Employee Performance Record": "ds_hrms_changes.permissions._employee_doc_has_permission",
}

# Every employee lands on their own analytics page after login.
role_home_page = {
	"Employee": "/desk/performance/employee-analytics",
	"Employee Self Service": "/desk/performance/employee-analytics",
	"Employee Manager": "/desk/performance/employee-analytics",
	"HR User": "/desk/performance/employee-analytics",
	"HR Manager": "/desk/performance/employee-analytics",
	"System Manager": "/desk/performance/employee-analytics",
}

# Employees/managers landing on bare /desk go straight to Employee Analytics.
before_request = ["ds_hrms_changes.setup.redirect_employee_desk_home"]

# Employees/managers only ever see the HRMS app on the apps screen/dock.
extend_bootinfo = ["ds_hrms_changes.setup._restrict_apps_screen"]


# Short method names used by the ESP32 firmware (v4.1).
override_whitelisted_methods = {
	# Our workspace charts never show the "Last synced …" caption (see api/chart_patch.py).
	"frappe.desk.doctype.dashboard_chart.dashboard_chart.get": "ds_hrms_changes.api.chart_patch.get_chart",
	"frappe.desk.doctype.number_card.number_card.get_result": "ds_hrms_changes.api.chart_patch.get_number_card_result",
	"biometric_heartbeat": "ds_hrms_changes.api.biometric.biometric_heartbeat",
	"biometric_get_command": "ds_hrms_changes.api.biometric.biometric_get_command",
	"biometric_get_device_status": "ds_hrms_changes.api.biometric.biometric_get_device_status",
	"biometric_get_fingerprints": "ds_hrms_changes.api.biometric.biometric_get_fingerprints",
	"biometric_update_command": "ds_hrms_changes.api.biometric.biometric_update_command",
}

# Auto-create Overtime Requests from check-out punches; mandatory employee
# documents are enforced on HR saves from our setup-created document types.
doc_events = {
	"Employee Checkin": {
		"after_insert": "ds_hrms_changes.ds_hrms_changes.doctype.overtime_request.overtime_request.create_from_checkin",
		"on_update": "ds_hrms_changes.ds_hrms_changes.doctype.overtime_request.overtime_request.create_from_checkin",
	},
	"Employee": {
		"validate": "ds_hrms_changes.overrides.employee_hooks.validate_employee_documents",
		"after_insert": "ds_hrms_changes.setup.sync_manager_role_for_employee",
		"on_update": "ds_hrms_changes.setup.sync_manager_role_for_employee",
	},
}

# Custom fields live in this app, not in edited upstream DocType JSON.
after_migrate = [
	"ds_hrms_changes.setup.create_ds_custom_fields",
	"ds_hrms_changes.setup.ensure_employee_document_types",
	"ds_hrms_changes.setup.ensure_dashboard_native_widgets",
	"ds_hrms_changes.setup.ensure_access_control",
	"ds_hrms_changes.setup.ensure_compact_page_type",
	"ds_hrms_changes.setup.remove_retired_compact_view",
	"ds_hrms_changes.setup.add_sidebar_links",
	"ds_hrms_changes.setup.remove_retired_page_names",
	"ds_hrms_changes.setup.add_report_icons",
	"ds_hrms_changes.setup.add_biometric_navigation",
	"ds_hrms_changes.setup.ensure_biometric_user",
	"ds_hrms_changes.setup.ensure_biometric_device",
	"ds_hrms_changes.setup.ensure_fingerprint_webpage",
	"ds_hrms_changes.setup.ensure_biometric_server_scripts",
	"ds_hrms_changes.setup.apply_hrms_frontend_overrides",
]

# Re-apply the HRMS frontend overrides after every build (survives HRMS upgrades).
after_app_build = [
	"ds_hrms_changes.setup.apply_hrms_frontend_overrides",
]

