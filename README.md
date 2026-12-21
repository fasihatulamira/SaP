# GIS Info (SaP LISTMAP)

Web dashboard for browsing cartography datasets (topography, land use, DTED, Sjungu), selecting records, and exporting Print / PDF / Word / Excel.

Live site: [https://gis-info-supabase.onrender.com](https://gis-info-supabase.onrender.com)

Stack: Python / Flask, Waitress, Supabase PostgreSQL. Deploy branch: `main`.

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
| `scripts/init_schema.py` | Create core tables if missing |
| `scripts/populate_data.py` | Demo seed data (**not for production**) |
| `supabase/migrations/` | Schema source of truth |
| `run_production.py`, `wsgi.py` | Production entry points |
| `render.yaml` | Render Blueprint (`branch: main`) |
| `docs/DEPLOY.md` | Deployment notes |
| `docs/DECISION_LOG.md` | Historical product/engineering decisions |
| `tests/` | Pytest suite |

## Requirements

- Python 3.10+ (Render uses 3.12)
- PostgreSQL (Supabase) via `DATABASE_URL`

## Local setup

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```

   Production installs `requirements.txt` only.

2. Copy the env template and set credentials:

   ```bash
   cp .env.example .env
   ```

   Set `DATABASE_URL` (Supabase URI) and auth passwords.

3. Apply schema (once):

   ```bash
   python scripts/init_schema.py
   ```

   On managed Supabase, prefer `supabase/migrations/`.

4. Optional demo seed if tables are empty (**local/staging only**):

   ```bash
   python scripts/populate_data.py
   ```

5. Run:

   ```bash
   python app.py
   ```

   Production: `python run_production.py`

6. Open http://127.0.0.1:5000 and sign in.

## Tests

```bash
python -m pytest -v
```

## Roles

| Role | Access |
|------|--------|
| **admin** | Full dashboard, CRUD, audit log (view/edit/delete documents) |
| **user** | Browse, select, export — no audit log |

## Render

- Service: `gis-info-supabase`
- Branch: `main`
- URL: [https://gis-info-supabase.onrender.com](https://gis-info-supabase.onrender.com)
- Build: `pip install -r requirements.txt`
- Start: `python run_production.py`
- Health: `/api/health`

See [docs/DEPLOY.md](docs/DEPLOY.md) for schema, env vars, and connection-string notes.
