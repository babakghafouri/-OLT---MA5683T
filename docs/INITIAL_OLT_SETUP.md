# Initial MA5683T setup — safe operator procedure

**Status: documentation only. No configuration commands are automatically applied.**

1. Connect the management workstation to an isolated OLT management network. Never expose Telnet to the Internet.
2. Identify the exact hardware/firmware and installed boards using supported read-only commands. Existing operator-observed deployment: MA5600V800R013C10 / SPC205; other releases remain unverified.
3. Prefer SSH with independently verified host keys. The legacy application currently auto-accepts unknown keys; do not rely on that behavior for sensitive environments.
4. Save and independently verify a full, timestamped configuration backup before any write.
5. Inventory management IP, VLAN, uplink, DBA, GPON line and service profiles, ONTs and service ports.
6. Generate a firmware-specific command plan, check references and duplicates, and require a second privileged approval.
7. Apply one verified operation at a time, read back its result, capture audit evidence and abort on failures.
8. Test the full procedure in a lab OLT with a test ONT before any production change.

The existing ONT command preview remains available. The **legacy apply endpoint is disabled by default** because it does not yet satisfy steps 4–8. `OLT_ENABLE_UNSAFE_LEGACY_APPLY=1` is a lab-only compatibility escape hatch, not a production-ready solution. Do not set it in production.

See [repository audit](REPOSITORY_AUDIT.md) for missing features and build risks.
