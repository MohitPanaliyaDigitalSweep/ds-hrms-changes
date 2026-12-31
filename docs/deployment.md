# Deployment and local development

## Local development (ds.localhost)

Standard dev stack — **no custom proxy, no asset watchers**:

```bash
cd <bench>
./start-stack.sh   # Redis (13000 cache / 11000 queue), Flask on 8000 with
                   # DEV_SERVER=true, Socket.IO on 9000, worker + scheduler
```

Key points (learned the hard way):

- `DEV_SERVER=true` makes boot report `window.dev_server = 1` so
  Socket.IO connects **directly to port 9000**. Without it, sockets fall
  back to the web port and fail. Watchers stay off so hashed island
  filenames never churn (stale hashed URLs are the #1 cause of
  “This page has not been built”).
- `webserver_host` must be set to `http://127.0.0.1` in
  `sites/common_site_config.json` so the realtime server’s internal auth
  fetch works (Node cannot resolve `*.localhost`).
- `server_script_enabled: 1` must be set in `common_site_config.json`,
  otherwise the biometric Server Script fixtures throw
  `ServerScriptNotEnabled`.
- After any rebuild, re-alias historical island hashes to the current
  build (`alias_islands.py` in the bench root, plus the dashboard-ui CSS
  shim chunk) and restart the web process so its in-memory `assets_json`
  cache picks up new hashes; verify boot assets return 200.
- **Caution:** never put a `<style src="...css">` in a *shared* component
  imported by a page entry — Rollup hoists it into a phantom CSS chunk
  import (`dashboard-ui.css_vue_type_style_…js`) that 404s and breaks
  the mount. Keep `dashboard-ui.css` imports in page entries only.
- The Werkzeug dev server auto-reloads Python changes, but hooks are
  cached in Redis: after changing `hooks.py`/`permissions.py`, run
  `bench --site <site> clear-cache` **after** restarting web/workers
  (clearing before the restart lets a still-running old worker rebuild
  the cache with the previous hook registry).

## Servers

Both servers run site `hr.local` from this repo (`version-16` → `main`).
SSH keys live on the workstation (`~/.ssh/`, mirrored from the Windows
machine); private keys must be mode `600` or OpenSSH ignores them.

### Server 1 — New (hal-server-890654)

| Item | Value |
| --- | --- |
| SSH | `ssh -i ~/.ssh/id_ed25519 frappe@129.121.187.246` (or `root@…` → `su - frappe`) |
| Bench | `/home/frappe/frappe/frappe-bench` (note the double `frappe`) |
| App | `/home/frappe/frappe/frappe-bench/apps/ds_hrms_changes` |
| Git remote | `upstream` → `MohitPanaliyaDigitalSweep/ds-hrms-changes` (branch `main`) |
| Node | v24.24.0 (`~/.nvm/versions/node/v24.24.0/bin` or `/usr/local/bin/node`) |
| Services | Supervisor groups `frappe-bench-web:*`, `frappe-bench-workers:*` (restart as root) |

### Server 2 — Old (129.121.161.25)

| Item | Value |
| --- | --- |
| SSH | `ssh -i ~/.ssh/id_ed25519 imran@129.121.161.25` (or `root@…` → `su - imran`) |
| Bench | `/home/imran/frappe/frappe-bench` |
| App | `/home/imran/frappe/frappe-bench/apps/ds_hrms_changes` |
| Git remote | `origin` → `Mohit-Panaliya/ds-hrms-changes` (branch `main`) |
| Node | v24.23.0 (`/home/imran/.nvm/versions/node/v24.23.0/bin`) |
| Services | Supervisor groups `frappe-bench-web:*`, `frappe-bench-workers:*` (restart as root; bench commands as `imran`) |

## Deploy procedure (both servers)

Run git as the bench owner (not root) to avoid dubious-ownership errors.
If `git pull` reports local changes would be overwritten, check
`git status` first — do not `reset --hard` without confirming you want
to discard server edits. Never write PATs into files; pass them inline
on the command line only when a remote needs credentials.

```bash
# as the bench owner (frappe@ Server 1 / imran@ Server 2)
cd <bench>/apps/ds_hrms_changes
git fetch <repo-url> main        # or: git pull upstream main   (Server 1)
                                 # or: git pull origin main     (Server 2)
git merge --ff-only FETCH_HEAD   # or: git reset --hard FETCH_HEAD

cd <bench>
bench --site hr.local migrate
export PATH=$HOME/.nvm/versions/node/<node-version>/bin:$PATH
bench build --app ds_hrms_changes
python3 alias_islands.py         # if present; re-alias historical island hashes
bench --site hr.local clear-cache   # AFTER restart, see below
```

Then as root:

```bash
supervisorctl restart frappe-bench-web:* frappe-bench-workers:*
bench --site hr.local set-maintenance-mode off   # safeguard after any failed migrate
bench --site hr.local clear-cache                # AFTER restart (hooks cache order matters)
```

Frontend-only changes in `overrides/hrms_frontend/` additionally need
`bench build --app hrms` **after** migrate has copied the overrides into
HRMS’s frontend sources (build bundles before the copy hook runs).

## Verification checklist

- `curl -H 'Host: hr.local' http://127.0.0.1:8000/login` → 200
- Socket.IO polling on the web port (80) and/or 9000 → 200
- All three island boot assets (JS+CSS) return 200; import graph has no
  missing chunks (check with a small script over `assets.json`)
- Employee login lands on `/desk/performance/employee-analytics`;
  bare `/desk` 302-redirects there; Administrator login works and is
  not redirected
- Transactional flow suite (savepoint-rolled-back): plain employee,
  manager, HR, and admin checks across leave/manual/overtime approvals,
  dashboards, salary slips, goals/KRA, documents gate, org chart, and
  biometric ingestion — exits non-zero on any failure

## Before deleting a bench (preflight audit)

Everything this app owns should be recreatable from
`ds_hrms_changes` code + a site DB restore. Before wiping a bench,
confirm nothing lives only outside the repo:

- **Git status per app** — stock apps must be clean except generated
  copies: `hrms/frontend/**` diffs are this app's overrides (source in
  `ds_hrms_changes/overrides/`, copied on migrate/build — verify with
  `diff -q` per file), and `islands/yarn.lock` churn is build noise.
  Any other modified file is a server-only edit: port it into
  `ds_hrms_changes` first.
- **Database customizations** — inventory Custom Fields, Property
  Setters, Server/Client Scripts, Custom DocTypes, non-standard
  Reports/Number Cards/Dashboard Charts/Pages/Print Formats/Web Pages,
  Roles/Role Profiles/Module Profiles, and DocPerm/Custom DocPerm counts
  per role. Anything not created by `setup.py` (custom fields, field
  order, DocPerm sweeps, profiles, biometric user/role, workspace
  widgets, sidebar links) is UI-only: either port it into setup or rely
  on the DB backup restore to carry it.
- **Settings values** — HR Settings that differ from code defaults
  (e.g. geolocation tracking, overtime/manual thresholds) are pinned in
  setup where behaviour depends on them; check the rest by eye.
- **Bench/site config** — `common_site_config.json` keys
  (`server_script_enabled: 1` is required), site `installed_apps`
  (decide the app set explicitly; e.g. `email_delivery_service` may be
  present in `apps.txt` without being installed on the site), and a
  fresh backup in `sites/<site>/private/backups` from today.
- **Secrets/config files** — DB credentials, encryption key, and any
  site secrets live in `site_config.json` and only survive via the
  backup restore; never copy them into the repo.

## Troubleshooting

- **Site stuck in read-only/maintenance after a failed migrate:**
  `bench --site hr.local set-maintenance-mode off`, restart web, re-run
  migrate after fixing the cause.
- **DocumentLockedError on Module Profile saves:** clear stale lock
  files under `sites/<site>/locks/` whose filename is
  `sha224("<DocType>:<name>")`, then retry. Profile creation in setup
  runs with `in_install` set so `update_all_users` executes inline
  instead of queueing (which is what leaves the stale lock).
- **New hooks not taking effect:** restart web/workers first, *then*
  `clear-cache` — the reverse order lets an old worker rebuild the
  Redis hook registry from the previous code.
- **“This page has not been built”:** rebuild the app, re-run the island
  alias step, restart web, and confirm every boot asset returns 200.
