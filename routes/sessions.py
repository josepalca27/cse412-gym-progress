"""ROSS: workout sessions + sets pages.

  1. ADD a workout session for the current user (INSERT into workout_session).
  2. ADD a set to a session (INSERT into workout_set).
  3. EDIT a set's reps / weight (UPDATE workout_set).
  4. DELETE a set (DELETE workout_set) and DELETE a whole session
     (its sets are deleted automatically by ON DELETE CASCADE).
  5. Filter sessions by date range (QUERY).
"""
from datetime import date

import psycopg2.errors
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import db

bp = Blueprint("sessions", __name__)


# Helpers
# Ownership check and date parsing shared by the routes below.

def _owns_session(session_id):
    rows = db.query("""SELECT 1
                       FROM workout_session
                       WHERE session_id = %s AND user_id = %s""", (session_id, session.get("user_id")))
    return bool(rows)


def _parse_date(raw):
    """'2026-12-06' -> date, blank/invalid -> None."""
    try:
        return date.fromisoformat(raw.strip()) if raw and raw.strip() else None
    except ValueError:
        return None


# Sessions
# List (with optional date filter), add, view and delete workout sessions for the current user.

@bp.route("/sessions")
def list_sessions():
    uid = session.get("user_id")
    start = _parse_date(request.args.get("start", ""))
    end = _parse_date(request.args.get("end", ""))
    sessions = db.query("""SELECT ws.session_id, ws.workout_date, ws.notes, COALESCE(r.name, '(no routine)') AS routine,
                                  COUNT(s.set_id) AS sets
                           FROM workout_session ws
                           LEFT JOIN workout_routine r ON r.routine_id = ws.routine_id
                           LEFT JOIN workout_set s ON s.session_id = ws.session_id
                           WHERE ws.user_id = %s
                             AND (%s::date IS NULL OR ws.workout_date >= %s::date)
                             AND (%s::date IS NULL OR ws.workout_date <= %s::date)
                           GROUP BY ws.session_id, ws.workout_date, ws.notes, r.name
                           ORDER BY ws.workout_date DESC, ws.session_id DESC""", (uid, start, start, end, end))
    routines = db.query("""SELECT routine_id, name
                           FROM workout_routine
                           WHERE user_id = %s
                           ORDER BY name""", (uid,))
    return render_template("sessions.html", sessions=sessions, routines=routines, start=start, end=end, today=date.today())


@bp.route("/sessions/add", methods=["POST"])
def add_session():
    uid = session.get("user_id")
    workout_date = _parse_date(request.form.get("workout_date", ""))
    notes = request.form.get("notes", "").strip() or None
    routine_raw = request.form.get("routine_id", "").strip()
    routine_id = int(routine_raw) if routine_raw.isdigit() else None

    if workout_date is None:
        flash("A valid date is required.", "error")
        return redirect(url_for("sessions.list_sessions"))
    if routine_id is not None and not db.query("""SELECT 1
                                                  FROM workout_routine
                                                  WHERE routine_id = %s AND user_id = %s""", (routine_id, uid)):
        flash("Routine not found.", "error")
        return redirect(url_for("sessions.list_sessions"))

    with db.transaction() as cur:
        new_id = db.next_id(cur, "workout_session", "session_id")
        cur.execute("""INSERT INTO workout_session (session_id, workout_date, notes, routine_id, user_id)
                       VALUES (%s, %s, %s, %s, %s)""", (new_id, workout_date, notes, routine_id, uid))
    flash("Session added.", "ok")
    return redirect(url_for("sessions.session_detail", session_id=new_id))


@bp.route("/sessions/<int:session_id>")
def session_detail(session_id):
    rows = db.query("""SELECT ws.*, r.name AS routine_name
                       FROM workout_session ws
                       LEFT JOIN workout_routine r ON r.routine_id = ws.routine_id
                       WHERE ws.session_id = %s AND ws.user_id = %s""", (session_id, session.get("user_id")))
    if not rows:
        abort(404)
    sets = db.query("""SELECT s.set_id, s.exercise_id, e.name AS exercise, s.reps, s.weight
                       FROM workout_set s
                       JOIN exercise e ON e.exercise_id = s.exercise_id
                       WHERE s.session_id = %s
                       ORDER BY s.set_id""", (session_id,))
    all_exercises = db.query("""SELECT exercise_id, name
                                FROM exercise
                                ORDER BY name""")
    return render_template("session_detail.html", ws=rows[0], sets=sets, all_exercises=all_exercises)


@bp.route("/sessions/<int:session_id>/delete", methods=["POST"])
def delete_session(session_id):
    if not _owns_session(session_id):
        abort(404)
    with db.transaction() as cur:
        # workout_set rows cascade automatically
        cur.execute("""DELETE FROM workout_session
                       WHERE session_id = %s""", (session_id,))
    flash("Session deleted (its sets were deleted with it).", "ok")
    return redirect(url_for("sessions.list_sessions"))


# Sets
# Add, edit (reps / weight) and delete the sets logged in a session.

@bp.route("/sessions/<int:session_id>/sets/add", methods=["POST"])
def add_set(session_id):
    if not _owns_session(session_id):
        abort(404)
    try:
        exercise_id = int(request.form["exercise_id"])
        reps = int(request.form["reps"])
        weight = float(request.form["weight"])
        with db.transaction() as cur:
            new_id = db.next_id(cur, "workout_set", "set_id")
            cur.execute("""INSERT INTO workout_set (set_id, session_id, exercise_id, reps, weight)
                           VALUES (%s, %s, %s, %s, %s)""", (new_id, session_id, exercise_id, reps, weight))
        flash("Set added.", "ok")
    except (KeyError, ValueError):
        flash("Pick an exercise and enter numbers for reps and weight.", "error")
    except psycopg2.errors.CheckViolation:
        flash("Reps must be greater than 0 and weight can't be negative.", "error")
    except psycopg2.errors.ForeignKeyViolation:
        flash("That exercise doesn't exist.", "error")
    return redirect(url_for("sessions.session_detail", session_id=session_id))


@bp.route("/sessions/<int:session_id>/sets/<int:set_id>/edit", methods=["POST"])
def edit_set(session_id, set_id):
    if not _owns_session(session_id):
        abort(404)
    try:
        reps = int(request.form["reps"])
        weight = float(request.form["weight"])
        with db.transaction() as cur:
            cur.execute("""UPDATE workout_set
                           SET reps = %s, weight = %s
                           WHERE set_id = %s AND session_id = %s""", (reps, weight, set_id, session_id))
            updated = cur.rowcount
        flash("Set updated." if updated else "Set not found.", "ok" if updated else "error")
    except (KeyError, ValueError):
        flash("Reps and weight must be numbers.", "error")
    except psycopg2.errors.CheckViolation:
        flash("Reps must be greater than 0 and weight can't be negative.", "error")
    return redirect(url_for("sessions.session_detail", session_id=session_id))


@bp.route("/sessions/<int:session_id>/sets/<int:set_id>/delete", methods=["POST"])
def delete_set(session_id, set_id):
    if not _owns_session(session_id):
        abort(404)
    with db.transaction() as cur:
        cur.execute("""DELETE FROM workout_set
                       WHERE set_id = %s AND session_id = %s""", (set_id, session_id))
    flash("Set deleted.", "ok")
    return redirect(url_for("sessions.session_detail", session_id=session_id))