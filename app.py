"""Gym Progress Tracker: Flask web app for the CSE 412 Phase 03 project.

Run (venv active, from this folder):
    read -s -p "DB password: " PGPASSWORD; export PGPASSWORD; echo
    export PGUSER=<your postgres user>
    python3 app.py
Then open http://127.0.0.1:5000
"""
import os

from flask import Flask, flash, redirect, render_template, request, session, url_for

import db
from routes.exercises import bp as exercises_bp   # Brandon: exercises + routines
from routes.progress import bp as progress_bp     # Jose: progress report
from routes.sessions import bp as sessions_bp     # Ross: workout sessions + sets
from routes.users import bp as users_bp           # Jose: users

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-secret")  
for blueprint in (users_bp, exercises_bp, sessions_bp, progress_bp):
    app.register_blueprint(blueprint)


@app.before_request
def pick_current_user():
    """The 'logged in' user is stored in the session. Default to the first user."""
    if request.endpoint == "static":
        return
    ids = [r["user_id"] for r in db.query("SELECT user_id FROM app_user ORDER BY user_id")]
    if session.get("user_id") not in ids:
        session["user_id"] = ids[0] if ids else None


@app.context_processor
def inject_users():
    users = db.query("SELECT user_id, username FROM app_user ORDER BY user_id")
    return dict(all_users=users, current_user_id=session.get("user_id"))


@app.route("/")
def dashboard():
    uid = session.get("user_id")
    totals = db.query(
        """SELECT COUNT(DISTINCT ws.session_id)           AS sessions,
                  COUNT(s.set_id)                         AS sets,
                  COALESCE(SUM(s.reps * s.weight), 0)     AS volume
           FROM workout_session ws
           LEFT JOIN workout_set s ON s.session_id = ws.session_id
           WHERE ws.user_id = %s""", (uid,))[0]
    routines = db.query("SELECT COUNT(*) AS n FROM workout_routine WHERE user_id = %s", (uid,))[0]["n"]
    recent = db.query(
        """SELECT ws.session_id, ws.workout_date, COALESCE(r.name, '(no routine)') AS routine,
                  COUNT(s.set_id) AS sets, COALESCE(SUM(s.reps * s.weight), 0) AS volume
           FROM workout_session ws
           LEFT JOIN workout_routine r ON r.routine_id = ws.routine_id
           LEFT JOIN workout_set s ON s.session_id = ws.session_id
           WHERE ws.user_id = %s
           GROUP BY ws.session_id, ws.workout_date, r.name
           ORDER BY ws.workout_date DESC, ws.session_id DESC
           LIMIT 5""", (uid,))
    return render_template("dashboard.html", totals=totals, routines=routines, recent=recent)


if __name__ == "__main__":
    app.run(debug=True)
