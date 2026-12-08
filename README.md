### DS HRMS Changes

Custom changes on top of Frappe HRMS for Digital Sweep

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch version-16
bench install-app ds_hrms_changes
```

### HRMS frontend overlays

The small HRMS UI changes are shipped in this app, not as edits to a fork of HRMS:

- `ds_hrms_changes/overrides/hrms_frontend/src/components/CheckInPanel.vue`
  — live "time today" timer on the home page. Starts on check-in, stops on
  check-out, restarts on a new check-in, and totals the day's sessions.
- `BottomTabs.vue`, `views/Home.vue`, `views/attendance/Dashboard.vue`,
  `views/expense_claim/Dashboard.vue` — hide the Expense tab/shortcuts and
  attendance/expense buttons.

`setup.py::apply_hrms_frontend_overrides` copies these files into a stock
HRMS frontend on every `migrate` and `build`, so they survive an HRMS upgrade.

### Biometric device sync

This app ships the DigitalSweep biometric protocol used by the ESP32/R307 device:

- Doctypes: `Biometric Device`, `Biometric Device Request`, `Biometric Device Command`, `Fingerprint Mapping`
- 10 Server Scripts (8 API methods, 2 DocType events) shipped as fixtures in `ds_hrms_changes/fixtures/`
- Web page: `fingerprint-registration`
- API methods are exposed with the short names the firmware calls (`biometric_heartbeat`, `biometric_get_command`, etc.) via `override_whitelisted_methods`.

Server Scripts must be enabled in the bench's **common_site_config.json**:

```json
{ "server_script_enabled": 1 }
```

On first migrate the app creates the role `Biometric Device API` and the device user `biometric@digital-sweep.com` with the firmware API credentials. Create a `Biometric Device` whose `api_user` is that user, then map fingerprint slots through `Fingerprint Mapping`.

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/ds_hrms_changes
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit
