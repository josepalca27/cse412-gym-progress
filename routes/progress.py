"""JOSE: progress report. QUERY with joins, GROUP BY and aggregates."""
from flask import Blueprint, render_template, request, session

import db

bp = Blueprint("progress", __name__)


@bp.route("/progress")
def progress():
    uid = session.get("user_id")

    # Personal records: heaviest weight, number of sessions and total volume per exercise
    records = db.query(
        """SELECT e.exercise_id, e.name,
                  MAX(s.weight)                       AS pr_weight,
                  COUNT(DISTINCT ws.session_id)       AS sessions,
                  SUM(s.reps * s.weight)              AS total_volume
           FROM workout_set s
           JOIN workout_session ws ON ws.session_id = s.session_id
           JOIN exercise e         ON e.exercise_id = s.exercise_id
           WHERE ws.user_id = %s
           GROUP BY e.exercise_id, e.name
           ORDER BY pr_weight DESC, e.name""", (uid,))

    # Progress over time for one exercise
    exercise_id = request.args.get("exercise_id", type=int)
    if exercise_id is None and records:
        exercise_id = records[0]["exercise_id"]
    history = []
    if exercise_id is not None:
        history = db.query(
            """SELECT ws.workout_date, MAX(s.weight) AS best_weight, COUNT(s.set_id) AS sets,
                      SUM(s.reps * s.weight) AS volume
               FROM workout_set s
               JOIN workout_session ws ON ws.session_id = s.session_id
               WHERE ws.user_id = %s AND s.exercise_id = %s
               GROUP BY ws.session_id, ws.workout_date
               ORDER BY ws.workout_date""", (uid, exercise_id))
    top = max((float(h["best_weight"]) for h in history), default=1) or 1
    return render_template("progress.html", records=records, history=history,
                           exercise_id=exercise_id, top=top)
