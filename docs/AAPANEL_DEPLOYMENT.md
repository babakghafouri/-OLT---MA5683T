# aaPanel staging (not production approved)

Use a separate checkout and virtual environment; do not overwrite the running site.
Keep the existing device catalog and encryption key outside Git. Back up the catalog
and existing service configuration with permissions 0600 before any deployment.
Do not rotate OLT_CREDENTIALS_KEY without migrating encrypted credentials.

Install requirements from web-source/requirements.txt and Gunicorn in the staging venv.
Set UI_PASSWORD, a persistent random SECRET_KEY, OLT_DEVICE_FILE (absolute path to a
staging copy), OLT_KNOWN_HOSTS (absolute path with independently verified SSH keys),
and the existing OLT_CREDENTIALS_KEY if applicable. Never commit these values.
Do not enable OLT_ENABLE_UNSAFE_LEGACY_APPLY.

From web-source run:
```sh
gunicorn --workers 1 --threads 8 --bind 127.0.0.1:8081 wsgi:app
```

One worker is required because the connection manager is process-local.
In aaPanel use an HTTPS reverse proxy to 127.0.0.1:8081, with the backend port
not publicly exposed. Test login, catalog reading, and read-only inventory on staging.
Do not switch olt.admin98.ir until all required functionality is validated.
Rollback the application by restoring the previous proxy target and service;
do not overwrite the live device catalog with a staging copy.
This procedure does not provide OLT configuration rollback.
