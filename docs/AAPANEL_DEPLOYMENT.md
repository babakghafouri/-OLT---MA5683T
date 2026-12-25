# Deployment for olt.admin98.ir — read-only OLT / local FTTH planning

The feature branch is for a staging deployment until hardware acceptance.
Device-side provisioning is prohibited in production, including the legacy flag.
No actual OLT command compatibility is certified by CI.

## First install / migration (Ubuntu with aaPanel)
Do not put the clone, keys, or device data in the public document root. Check
the existing service, checkout and data paths first. Stop the previous service
before copying its state; preserve its original device IDs and Fernet key.
Never overwrite an existing destination. Back up the entire old private state
directory and previous service environment (root-only) to separate protected storage.

```sh
git clone --branch feature/ma5683t-ftth-management --single-branch https://github.com/babakghafouri/-OLT---MA5683T.git /opt/olt-manager
cd /opt/olt-manager
python3 -m venv .venv
.venv/bin/pip install -r web-source/requirements.txt
.venv/bin/python -m unittest discover -s web-source -p 'test_*.py' -v
sudo useradd --system --home-dir /var/lib/olt-manager --shell /usr/sbin/nologin olt-manager
sudo install -d -m 0700 -o olt-manager -g olt-manager /var/lib/olt-manager
sudo install -d -m 0750 -o root -g olt-manager /etc/olt-manager
sudo cp --no-clobber deploy/olt.env.example /etc/olt-manager/olt.env
sudo chmod 0600 /etc/olt-manager/olt.env
```

If account or files already exist, reuse them rather than running creation steps
again. Copy existing devices.json with owner olt-manager, mode 0600, ONLY if the
target doesn't exist. Preserve the existing OLT_CREDENTIALS_KEY exactly; don't
rotate it. Generate new SECRET_KEY using `openssl rand -hex 32`; generate a
separate backup key using `.venv/bin/python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'`.
Set a strong unique UI_PASSWORD (at least 12 chars) and the precise management
CIDRs in OLT_ALLOWED_NETWORKS. Set OLT_KNOWN_HOSTS to a file containing SSH public
host keys whose fingerprints were independently verified with the operator.
Install it with root:olt-manager ownership and mode 0640. Telnet is disabled
unless explicitly allowed on an isolated management VPN. No public SSH/Telnet
forwarding. Limit egress by firewall to actual OLTs as defense in depth.

Check service port 18080 is unused. Then install only the new dedicated unit:
```sh
sudo install -m 0644 deploy/olt-manager.service /etc/systemd/system/olt-manager.service
sudo systemctl daemon-reload
sudo systemctl enable --now olt-manager
curl --fail http://127.0.0.1:18080/healthz
sudo journalctl -u olt-manager -n 40 --no-pager
```

In aaPanel create/use the dedicated site olt.admin98.ir and enable its TLS
certificate and HTTPS redirect. Configure reverse proxy to 127.0.0.1:18080
using deploy/nginx-location.conf (merge with its existing location /; no
duplicate). Validate via aaPanel Nginx config check before reload. Restrict panel
access via VPN/IP firewall where possible. Do not expose port 18080 publicly.
Do not alter other sites. Use one Gunicorn worker; connections are process-local.

Verify HTTPS login, existing device catalog, FTTH draft page, backup and restore
on a staging device record, and read-only inventory on an approved OLT. Confirm
that POST /api/apply returns 403 when connected and that cross-origin requests
are rejected. This does not certify firmware write compatibility.

## Pull/update
From the existing feature-branch checkout:
```sh
git status --short
git branch --show-current
git rev-parse HEAD
git pull --ff-only origin feature/ma5683t-ftth-management
.venv/bin/pip install -r web-source/requirements.txt
.venv/bin/python -m unittest discover -s web-source -p 'test_*.py' -v
```
Only after successful tests and a private state backup, restart the dedicated
service and check health. Keep the previous commit ID, venv/release, and proxy
target for rollback. Avoid reset --hard on a dirty checkout.

## Backup / rollback boundaries
The FTTH page stores validated draft records and append-only local revisions in
SQLite. Rollback creates a new revision; encrypted exports are bound to the
device ID and require the separate backup key for restore. Restore previews
before confirmation. Neither operation sends commands to the OLT.
For whole-app recovery, stop the service and copy devices.json, ftth.sqlite3
(if present), any SQLite sidecars, and the private env/known_hosts into encrypted
offline storage. Keep keys separately protected. Restore into an isolated
directory first, verify integrity and keys, then migrate while stopped; retain
the prior data directory. Never restore an old catalog over newer live data
without reconciling changes.

For hardware recovery, obtain a firmware-specific verified backup and tested
rollback procedure using vendor tools and a lab OLT. Automated hardware
configuration backup/restore/apply is intentionally not certified or enabled.


### Encrypted whole-panel state backup
While the service is stopped, run the following from the checkout using an
authorized root shell with the existing OLT_BACKUP_KEY securely loaded in the
environment (do not put keys in shell history or the repository). This uses the
standard deployment state filenames; custom paths must be staged under these
names first. The destination directory for restore must not exist.

```sh
.venv/bin/python web-source/state_backup.py backup /var/lib/olt-manager /root/olt-state-20261225.enc
.venv/bin/python web-source/state_backup.py inspect /root/olt-state-20261225.enc
.venv/bin/python web-source/state_backup.py restore-new /root/olt-state-20261225.enc /root/olt-recovered
```

The archive is authenticated-encrypted and validates file integrity before
recovery. Separately back up the service environment and verified known_hosts
securely; the credentials key must match the encrypted device passwords.
Review recovered device IDs, profiles and revisions before a manual migration.
The tool does not overwrite existing live data or send OLT commands.
