# MA5683T repository audit — 2026-12-25

## Basis
Audited GitHub branches `main` (400ebe4c2e91b4272fac53844b556e9ae76fb4b7) and `web-multi-olt` (a3af1dfa5856990e0627fea315502bd023dee217). This feature branch is deliberately based on `web-multi-olt` to preserve the newest multi-OLT UI and parser improvements. No production OLT was contacted.

## Verified application stack
- Python Flask backend in `web-source/app.py`, inline HTML/JavaScript dashboards (`index.html`, `management.html`).
- Custom interactive Telnet socket client, SSH via Paramiko.
- File-based JSON device catalog; optional Fernet-encrypted credentials using `OLT_CREDENTIALS_KEY`.
- Read-only live CLI monitoring for boards, resources, alarms, uplinks, PON ports, and ONT optical/service details.
- Existing ONT auto-discovery, command preview, and legacy ONT apply endpoint.
- `test-web.yml` runs Python compilation, unittest and JS syntax checks on `web-multi-olt`.
- `build-exe.yml` on main packages a **different source**: a ZIP archive plus compressed patch, then PyInstaller. It does not package `web-source` directly.
- Last observed web validation, run 42304232249 on November 6, 2026, was successful. The workflow on this new feature branch must be separately triggered and checked.

## Critical risks confirmed in current source
1. SSH `paramiko.AutoAddPolicy()` silently trusts unknown host keys. Require strict trust/pinning and documented enrollment.
2. With `UI_PASSWORD` unset, `guard()` allows API access, including mutation routes. No operator roles or CSRF protection.
3. `/api/plan` returns raw command arrays but `/api/apply` independently regenerates and executes a supplied payload; no signed plan token, expiry, version validation, backup, second approval, or read-after-write success gate.
4. `build_plan()` silently defaults line/service profile IDs to 12, does not verify references/capacity/conflicts on the live OLT, and assumes fixed provisioning CLI syntax.
5. Error handler returns raw exception strings and logs details without systematic redaction.
6. Windows packaging source and web feature source are divergent; a successful legacy EXE build cannot validate the latest web UI.
7. No simulator fixtures, transaction journal, rollback planner, or firmware compatibility registry was present in the audited tree.
8. Default device catalog path is within source directory, with write access/packaging implications.

## Compatibility and operational safety
- Existing README provides some *operator-observed* MA5600V800R013C10 / SPC205 outputs, including `display emu`, `display board 0`, `display resource occupancy cpu/mem/message`, and `display temperature 0/<active-slot>`.
- These are not a validated, exhaustive provisioning compatibility matrix. Installed board types must be detected.
- Legacy hardcoded commands `ont add`, `service-port`, `save` are NOT certified for production by this audit.
- Preserve all read-only monitoring behavior. Block legacy write paths until explicit administrator plan review, reliable backup, firmware-specific verification, and device-lab testing exist.
- Do not expose Telnet outside isolated management networks.

## Delivery sequence
1. Repository-backed audit and safety interlocks; add a read-only simulator/test fixtures and validate CI.
2. Separate command registry, transport/session safety and config backup module.
3. Read-only discovery of VLAN, DBA, GPON profiles and ONT dependencies.
4. Two-stage, version-aware provisioning plan with explicit approval and read-after-write verification; only after simulator and lab validation.
5. Subscriber inventory and plans, monitoring/history, reporting, role controls and Windows EXE consolidation.

## Status
Audit based on actual GitHub tree, README, app implementation, workflow configuration and commit history: **IMPLEMENTED**.
Simulator test execution: **NOT VERIFIED** as of this audit.
Real OLT provisioning: **NOT VERIFIED**, not authorized for automatic execution.
Windows EXE of newest web-source: **NOT VERIFIED**.
