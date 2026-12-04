# NetPulse Django

An independent Django learning workspace for the NetPulse device-monitoring scenario. It uses Django ORM, the default SQLite database, Django Admin, server-rendered templates, and plain CSS. It does not import the earlier FastAPI/React application or its database.

## Setup

Python 3.12 or newer is recommended. From the workspace root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test
```

Windows PowerShell equivalent:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
```

The isolated SQLite database is `db.sqlite3` at the workspace root and is excluded from Git. Create an administrator interactively; choose a username and password locally, and never commit or share the credentials:

```bash
python manage.py createsuperuser
```

Start the development server on the verified lab port:

```bash
python manage.py runserver 127.0.0.1:8085
```

Open the dashboard at <http://127.0.0.1:8085/> and the Django Admin at <http://127.0.0.1:8085/admin/>. Sign in with the superuser you created, then use **Devices** for Admin CRUD.

## Django project and app

`netpulse_django/` is the project configuration: settings, root URL routing, and ASGI/WSGI entry points. `devices/` is the reusable app that owns the `Device` model, migrations, Admin setup, views, tests, and seed command.

## Model and migrations

The `Device` model stores a unique device ID, name, type, IP address, online/offline status, location, and creation timestamp. The generated initial schema migration is `devices/migrations/0001_initial.py`.

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

## Dashboard and MTV request flow

Routes are `/` for the overview, `/devices/` for inventory, and `/admin/` for Django Admin. The dashboard aggregates total, online, offline, and distinct-location counts from the ORM. Inventory search accepts a device name, ID, IP address, or location; type and status filters can be combined.

The request flow is: browser -> URL route -> view -> model/ORM -> SQLite -> template -> browser. Django templates render the server-side response; no React or REST API is used.

## Seed data

Run the idempotent command as often as needed:

```bash
python manage.py seed_devices
```

It uses `get_or_create(device_id=..., defaults=...)`, so matching learner-created rows are left unchanged and no rows are deleted. On an otherwise empty database, the first run creates 15 devices (5 Routers, 5 Switches, 5 Servers), with 11 Online, 4 Offline, across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. The second run creates 0 and reports 15 existing. Dashboard counts always reflect the actual database, including any learner records.

## ORM examples

```bash
python manage.py shell
```

```python
from devices.models import Device

Device.objects.all()  # SELECT all device rows
Device.objects.count()  # SELECT COUNT(*)
Device.objects.filter(status="Online")  # WHERE status = 'Online'
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="server")  # case-insensitive LIKE search
```

The ORM turns Python querysets into parameterized SQL for SQLite; querysets can be filtered and counted without writing SQL directly.

## Verification checklist

```bash
python manage.py seed_devices
python manage.py seed_devices
python manage.py check
python manage.py test
```

- Confirm the first and second seed outputs and expected totals on a fresh database.
- Screenshot `/admin/` showing Devices and its Add/Change actions after signing in.
- Screenshot `/` showing 15 total, 11 online, 4 offline, and 5 locations on a fresh database.
- Try inventory search and combined status/type filters, then clear the filters.
- Use **Add device** and confirm the Django Admin device form opens. Saving requires an authenticated superuser.