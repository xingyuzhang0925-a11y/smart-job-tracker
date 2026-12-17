# JobTrack – Smart Job Tracker

A web app for managing a job search. It keeps every application in one place, moves each one through an 11-stage workflow on a Kanban board, reminds you about interviews and follow-ups, and turns the history of status changes into statistics.

- **Live demo:** http://124.220.102.179 (log in with user name `demo`, password `demo1234`)
- **API documentation:** http://124.220.102.179/docs

The interface and the demo data are in Chinese, because the first version was built for Chinese job sites. The screenshots below have English captions.

## Screenshots

| Dashboard: funnel, reminders and insights | Kanban board: drag a card to change its status |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Kanban board](docs/screenshots/kanban.png) |

| Analytics: funnel, status counts, channels and cities | Calendar: interviews and follow-ups |
|---|---|
| ![Analytics](docs/screenshots/analytics.png) | ![Calendar](docs/screenshots/calendar.png) |

## Features

- **Accounts.** Register and log in. Passwords are stored as bcrypt hashes. Each user sees only their own data.
- **Applications.** Create, edit, search and filter applications. Move them through 11 statuses, from wish list to offer, on a drag-and-drop board or in a list.
- **Event log.** Every status change is saved as an event. The timeline of an application and the time statistics come from these events.
- **Reminders.** A reminder is created two hours before an interview and seven days after applying. The dashboard shows today's interviews and overdue follow-ups.
- **Resumes.** Keep several resume versions, upload PDF or text files, and compare which version fits a job advert best.
- **Analytics.** A conversion funnel, counts by channel, city and industry, average response time, and a daily trend.
- **Assistant.** Paste a job advert to fill in the application form, score a resume against the advert, and draft follow-up messages, interview questions and interview reviews.
- **Import and export.** CSV and Excel.

## How the AI features work

The assistant can call a language model through an OpenAI-compatible API (DeepSeek by default). Every AI feature also has a rule-based version: regular expressions and a skill dictionary for parsing, and a fixed formula for the match score.

If no API key is set, or the call times out (40 seconds), fails, or returns broken JSON, the app returns the rule-based result. So every feature keeps working without a model.

The public demo has no API key, so it shows the rule-based results.

## Tech stack

| Part | Technology |
|---|---|
| Back end | Python, FastAPI, SQLAlchemy 2, Pydantic, PyJWT, bcrypt, httpx, pandas |
| Database | SQLite on the live server; the Docker Compose file uses PostgreSQL |
| Front end | React 18, TypeScript, Vite, Ant Design, ECharts, dnd-kit |
| Deployment | Nginx in front of uvicorn, run as a systemd service on a CentOS 7 cloud server |

## How it is built

```
Browser (React)  →  Nginx  →  FastAPI (uvicorn)  →  SQLAlchemy  →  SQLite
                      │             │
              serves the built      └→ language model API (optional)
              front end
```

- The front end sends the login token in the `Authorization` header. A dependency in `backend/app/deps.py` checks the token on every protected route.
- Queries filter by the current user's id. A request for another user's record gets `404`.
- The database has five tables: `users`, `resumes`, `applications`, `application_events` and `reminders`.
- When a status changes, the back end writes a row to `application_events` with the old and new status. `backend/app/services/analytics.py` reads these rows to calculate response time, process time and interview rounds.

## Project layout

```
backend/
  app/
    main.py            the FastAPI app and its routes
    models.py          the five database tables
    routers/           auth, applications, resumes, analytics, reminders, ai
    services/          analytics, rule-based parsing and matching, model calls, reminders, CSV
  tests/               automated tests (pytest)
  seed.py              creates the demo account and sample data
frontend/
  src/pages/           one file per page: dashboard, Kanban, list, calendar, analytics, assistant
scripts/               deployment scripts (see scripts/README.md)
docker-compose.yml     optional Docker setup with PostgreSQL
```

## Run it locally

You need Python 3.11 or later and Node.js 18 or later.

Back end:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python seed.py                   # optional: demo account and sample data
uvicorn app.main:app --reload --port 8000
```

Front end, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The development server passes `/api` requests to port 8000.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

There are 14 tests. They use a temporary SQLite database and never call a real language model.

| File | What it checks |
|---|---|
| `tests/test_auth.py` | login works, a wrong password is refused, passwords are stored as bcrypt hashes, requests without a valid token get `401` |
| `tests/test_applications.py` | a user cannot read, change or delete another user's application; a status change adds an event; applying creates a follow-up reminder seven days later |
| `tests/test_ai_fallback.py` | job adverts are parsed by rules when no key is set; a failed model call or a broken reply returns the rule-based result |

## Deployment

The live site runs without Docker:

- a CentOS 7 cloud server
- Nginx serves the built React files and passes `/api` to uvicorn on port 8000
- uvicorn runs as a systemd service named `jobtrack`, which restarts automatically
- the data is in a SQLite file
- Python 3.11 was compiled on the server against OpenSSL 1.1, because CentOS 7 ships an older OpenSSL that Python 3.11 cannot use

`scripts/bootstrap.sh` sets all of this up. The repository also contains a Docker Compose file with PostgreSQL, Redis and Nginx. It is not used on the live site, and the code does not use Redis yet.

## Known limitations

- **Two statistics use a loose definition.** The funnel counts every rejected application as "interviewed", even when it was rejected before an interview. The interview rate per channel includes wish-list items that were never sent. Both should be calculated from the event log.
- **Chinese only.** The interface, the demo data and the parsing rules are written for Chinese job adverts. An English advert is parsed poorly without a language model.
- **No database migrations.** The tables are created when the app starts.
- **Security.** CORS allows every origin, the login token lasts seven days, there is no limit on login attempts, and the demo site uses HTTP. Any visitor can also change the demo account's password.

## Documentation in Chinese

- `使用说明书.md`: user guide
- `智能求职申请追踪+数据分析平台-说明书.md`: technical manual
- `方案.md`: the original plan. It lists PostgreSQL, Redis and Alembic, which the current version does not use in production.
