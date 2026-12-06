"""ROSS: workout sessions + sets pages.

Already working: the sessions list and a read-only session detail page (so the menu links work).
TODO (each must run a real SQL statement, the video needs Insert / Update / Delete / Query):
  1. ADD a workout session for the current user: date, notes, optional routine (INSERT into workout_session).
  2. On the session detail page: ADD a set (exercise, reps, weight) (INSERT into workout_set).
  3. EDIT a set's reps / weight (UPDATE workout_set).
  4. DELETE a set (DELETE workout_set) and DELETE a whole session
     (its sets are deleted automatically by ON DELETE CASCADE).
  5. Optional: filter sessions by date range (QUERY).

HOW:
  * Read data:   rows = db.query("SELECT ... WHERE x = %s", (value,))      # list of dicts
  * Change data: with db.transaction() as cur:
                     new_id = db.next_id(cur, "workout_set", "set_id")     # IDs are NOT auto-numbered
                     cur.execute("INSERT INTO workout_set (...) VALUES (%s, ...)", (new_id, ...))
  * Always pass user input as %s parameters, never build SQL with f-strings.
  * Show messages with flash("text", "ok") or flash("text", "error").
  * Current user: session.get("user_id").   Templates live in templates/.
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import db

bp = Blueprint("sessions", __name__)


@bp.route("/sessions")
def list_sessions():
    sessions = db.query(
        """SELECT ws.session_id, ws.workout_date, ws.notes, COALESCE(r.name, '(no routine)') AS routine,
                  COUNT(s.set_id) AS sets
           FROM workout_session ws
           LEFT JOIN workout_routine r ON r.routine_id = ws.routine_id
           LEFT JOIN workout_set s ON s.session_id = ws.session_id
           WHERE ws.user_id = %s
           GROUP BY ws.session_id, ws.workout_date, ws.notes, r.name
           ORDER BY ws.workout_date DESC, ws.session_id DESC""", (session.get("user_id"),))
    return render_template("sessions.html", sessions=sessions)


@bp.route("/sessions/<int:session_id>")
def session_detail(session_id):
    rows = db.query("SELECT * FROM workout_session WHERE session_id = %s AND user_id = %s",
                    (session_id, session.get("user_id")))
    if not rows:
        abort(404)
    sets = db.query(
        """SELECT s.set_id, e.name AS exercise, s.reps, s.weight
           FROM workout_set s JOIN exercise e ON e.exercise_id = s.exercise_id
           WHERE s.session_id = %s ORDER BY s.set_id""", (session_id,))
    return render_template("session_detail.html", ws=rows[0], sets=sets)
