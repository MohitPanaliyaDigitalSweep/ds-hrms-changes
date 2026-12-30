# Rust port status (rust-anything)

Checked with `rust-anything analyze` (v6.1.0): 1 package, 22 units —
15 ready, 7 caution, 0 blocked.

Only the pure-logic units are port candidates:

- `overrides/` (employee document validation)
- `permissions.py` (tier/row-access logic)
- `manual_attendance_checkin_request/` (quota + apply/revert logic)
- `overtime_request/` (threshold/minutes + performance rebuild)

The Frappe-bound `api/` unit (readiness 0) and the Vue island pages stay
in Python/JS. No Rust port has been bridged yet — a first-unit port
needs an explicit end-state decision (replace / bindings / scaffold)
before `bridge`. See the rust-anything skill workflow:
analyze → bridge → record → port → build → diff → shadow → gate.
