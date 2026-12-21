# GIS Info (SaP LISTMAP)

Web dashboard for browsing cartography datasets (topography, land use, DTED, Sjungu), selecting records, and exporting Print / PDF / Word / Excel.

Stack: Python / Flask, Waitress, and any **PostgreSQL 14+** database. The app talks to PostgreSQL through `DATABASE_URL` or discrete `DB_*` variables. Supabase is optional; a self-hosted PostgreSQL server works the same way.

This guide is for a developer taking over `main` and getting the project running locally with their own PostgreSQL database.

## File map

| Path | Role |
|------|------|
| `app.py` | Flask routes, auth gates, exports, audit APIs |
| `auth.py` | Login, session roles (`admin` / `user`) |
| `config.py` | Environment-driven settings |
| `database.py` | PostgreSQL access and schema helpers |
| `audit.py` | Audit log writer |
| `export_docx.py`, `export_xlsx.py`, `export_filenames.py` | Document export |
| `templates/`, `static/` | UI |
| `.env.example` | Template for local and production environment variables |
| `scripts/init_schema.py` | Create core tables if missing |
| `scripts/populate_data.py` | Demo seed data (**not for production**) |
| `supabase/migrations/` | Schema source of truth |
| `requirements.txt` | Production Python dependencies |
| `requirements-dev.txt` | Production dependencies plus pytest |
| `run_production.py`, `wsgi.py` | Production entry points |
| `render.yaml` | Optional Render Blueprint (`branch: main`) |
| `docs/DEPLOY.md` | Optional Render / hosted-deploy notes |
| `docs/DECISION_LOG.md` | Historical product/engineering decisions |
| `tests/` | Pytest suite |

## Requirements

- Python 3.10+ (`runtime.txt` pins 3.12.8 for hosted deploys)
- PostgreSQL 14+ (any PostgreSQL database: local install, a VM, Docker, or a managed host)
- Git, or a ZIP of `main`
- Network access from the app machine to the PostgreSQL host and port

Create an empty database and a user that can connect to it before you start. Example on a local PostgreSQL install:

```bash
psql -U postgres -c "CREATE USER sap WITH PASSWORD 'choose-a-strong-password';"
psql -U postgres -c "CREATE DATABASE sap OWNER sap;"
```

## Local setup

Run every command from the repository root unless a step says otherwise.

### Step 1: Get the code

Clone the repository:

```bash
git clone https://github.com/fasihatulamira/SaP.git
cd SaP
```

Or download the ZIP of `main` from GitHub (**Code → Download ZIP**), extract it, and `cd` into the extracted folder (often named `SaP-main`).

If you cloned with Git, confirm you are on `main`:

```bash
git checkout main
```

### Step 2: Create a virtual environment and install dependencies

Create the virtual environment.

macOS / Linux:

```bash
python3 -m venv .venv
```

Windows:

```powershell
python -m venv .venv
```

Activate it.

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that same window, then activate again.

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Install development dependencies (app packages plus pytest):

```bash
pip install -r requirements-dev.txt
```

Leave the virtual environment active for the remaining steps.

### Step 3: Create `.env` and set credentials

Copy the template.

macOS / Linux:

```bash
cp .env.example .env
```

Windows:

```bat
copy .env.example .env
```

Open `.env` in an editor and replace the placeholder values. `.env` is gitignored; do not commit it.

**`DATABASE_URL`** — preferred. A PostgreSQL URI for *your* database:

```env
DATABASE_URL=postgresql://sap:choose-a-strong-password@localhost:5432/sap
```

If the server requires TLS, append `?sslmode=require`. `postgres://` is accepted and normalized to `postgresql://`. When `DATABASE_URL` is set, the app ignores the discrete `DB_*` variables.

**Discrete PostgreSQL settings** — use these only when `DATABASE_URL` is unset:

```env
# DATABASE_URL=
DB_HOST=localhost
DB_PORT=5432
DB_USER=sap
DB_PASSWORD=choose-a-strong-password
DB_NAME=sap
DB_SSL=false
```

Set `DB_SSL=true` when the server requires TLS. Defaults if a discrete variable is omitted: `DB_HOST=localhost`, `DB_PORT=5432`, `DB_NAME=postgres`.

**`SECRET_KEY`** — a long random string used to sign session cookies. Generate one:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the output into `.env`:

```env
SECRET_KEY=paste-the-generated-value-here
```

**Login accounts** — set both roles before you start the app:

```env
AUTH_ENABLED=True
AUTH_ADMIN_USERNAME=admin
AUTH_ADMIN_PASSWORD=choose-an-admin-password
AUTH_USER_USERNAME=user
AUTH_USER_PASSWORD=choose-a-user-password
```

Keep `APP_ENV=development` for local work. Leave `FLASK_HOST=127.0.0.1` and `FLASK_PORT=5000` unless you need a different local bind.

A minimal local `.env` looks like this:

```env
APP_ENV=development
SECRET_KEY=paste-the-generated-value-here
DATABASE_URL=postgresql://sap:choose-a-strong-password@localhost:5432/sap
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=False
AUTH_ENABLED=True
AUTH_ADMIN_USERNAME=admin
AUTH_ADMIN_PASSWORD=choose-an-admin-password
AUTH_USER_USERNAME=user
AUTH_USER_PASSWORD=choose-a-user-password
```

### Step 4: Initialize the database schema (once)

Create the core tables on the database configured in `.env`:

```bash
python scripts/init_schema.py
```

A successful run prints `Schema OK.`

Alternatively, apply the SQL in `supabase/migrations/` directly to your PostgreSQL database, in filename order:

1. `supabase/migrations/20260820120000_listmap_schema.sql` — tables, indexes, and row-level security
2. `supabase/migrations/20260820124600_gis_info_render_grants.sql` — grants for the hosted Render database role `gis_info_render`. Skip this file on a self-hosted PostgreSQL database that does not use that role.

`psql` does not read `.env`. Pass the same URI you put in `DATABASE_URL`:

```bash
psql "postgresql://sap:choose-a-strong-password@localhost:5432/sap" -f supabase/migrations/20260820120000_listmap_schema.sql
```

Optional demo rows, only when the catalog tables are empty:

```bash
python scripts/populate_data.py
```

**Warning:** `scripts/populate_data.py` is for local or testing databases only. Do not run it against production. The script refuses to seed when `APP_ENV=production`.

### Step 5: Run the app locally

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and sign in with the `admin` or `user` username and password from `.env`.

- **admin** can browse, edit records, and use the audit log
- **user** can browse, select, and export

Stop the server with `Ctrl+C`.

### Step 6: Verify with tests

```bash
python -m pytest -v
```

The suite mocks database access, so it does not need a live PostgreSQL connection. A passing run ends with all tests marked `PASSED`.

## Roles

| Role | Access |
|------|--------|
| **admin** | Full dashboard, CRUD, audit log (view/edit/delete documents) |
| **user** | Browse, select, export — no audit log |
