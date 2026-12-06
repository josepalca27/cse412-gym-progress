# Gym Progress Tracker (CSE 412, Phase 03)

Flask + PostgreSQL web app on the Phase 2 `gym_progress` database.

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
createdb -U postgres gym_progress
psql -U postgres -d gym_progress -f database/gym_progress_dump.sql   # full schema + data
read -s -p "DB password: " PGPASSWORD; export PGPASSWORD            # run on its own line
python3 app.py                                                       # http://localhost:5000
```
Optional env vars: `PGUSER` (default postgres), `PGDATABASE` (default gym_progress), `PGHOST`, `PGPORT`.
`database/schema.sql` holds only the table definitions.

## Who owns what
| Area | File(s) | Owner |
|---|---|---|
| Dashboard, users, progress/records, DB helpers | `app.py`, `db.py`, `routes/users.py`, `routes/progress.py` | Jose |
| Exercises + routines | `routes/exercises.py`, `templates/exercises.html`, `templates/routines.html` | Brandon |
| Sessions + sets | `routes/sessions.py`, `templates/sessions.html`, `templates/session_detail.html` | Ross |

Each owner's file starts with a TODO list. IDs are not auto-numbered: use `db.next_id()` inside `db.transaction()`.

## Git workflow
Work only in your own files, then `git pull --rebase` before `git push` to avoid conflicts.
