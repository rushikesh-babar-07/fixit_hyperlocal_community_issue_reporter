# FixIt 2.0 — Hyperlocal Community Issue Reporter

FixIt is a Flask-based civic-tech platform for reporting, supporting and tracking local community issues. The 2.0 redevelopment keeps the existing Flask and SQLAlchemy application while introducing a responsive hybrid interface and Gemini-powered issue assistance.

## Current capabilities

- Citizen registration, sign-in and issue reporting
- Photo attachments and community upvotes
- Issue status management and priority scoring
- Citizen report dashboard and administrator queue
- Monthly and category analytics
- Gemini suggestions for issue category, severity, triage priority and possible duplicates

Gemini analysis is advisory only. It does not submit reports, alter issue status or make official decisions.

## Tech stack

- Python and Flask
- Flask-SQLAlchemy and SQLite (initial local database)
- Flask-Login
- Bootstrap 5 and custom responsive CSS
- Google Gen AI Python SDK (Gemini Developer API)

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`.
4. Add your Gemini API key to `GEMINI_API_KEY`. Create a key in Google AI Studio.
5. Set a long random `SECRET_KEY`.
6. Optional: on a fresh database, set `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` before the first run to create an administrator. Use a unique strong password; do not use a public demo credential.
7. Start the application:

   ```bash
   python app.py
   ```

The app creates its SQLite tables on startup. Existing database records are not intentionally dropped by this setup.

## Gemini configuration

Environment variables:

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Google AI Studio API key (required for AI analysis) |
| `GEMINI_MODEL` | Model identifier; defaults to `gemini-2.5-flash` |
| `SECRET_KEY` | Flask session signing key |
| `FLASK_DEBUG` | Set to `1` only for local development |
| `BOOTSTRAP_ADMIN_EMAIL` | Optional first administrator email |
| `BOOTSTRAP_ADMIN_PASSWORD` | Optional first administrator password |

If the Gemini key is missing or the API is unavailable, the rest of the reporting application remains usable and the AI analysis endpoint returns a clear service error.

Never commit `.env`, API keys, production secrets, local databases or private uploads.

## Important deployment notes

- Set `SECRET_KEY` and `GEMINI_API_KEY` as deployment environment secrets.
- Keep `FLASK_DEBUG=0` in production.
- Use HTTPS and a production WSGI server.
- Configure persistent storage for the SQLite database and uploaded photos, or migrate to PostgreSQL and object storage before scaling.
- Add database migrations before changing existing model columns.
- Configure CSRF protection and stricter upload validation before exposing all write routes publicly.

## Development

The 2.0 work is being developed on `feature/fixit-2.0`. The existing `main` branch is kept separate until the upgrade is reviewed and tested.
