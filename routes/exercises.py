"""BRANDON: exercises + routines pages.

Already working: the two list pages (so the menu links work).
TODO (each must run a real SQL statement, the video needs Insert / Update / Delete / Query):
  1. Exercises: SEARCH by name (QUERY with ILIKE), ADD exercise + muscle groups (INSERT),
     EDIT exercise (UPDATE), DELETE exercise (DELETE; exercise_muscle_group and
     routine_exercise rows are deleted with it, but a exercise that already has workout_set
     rows can NOT be deleted: show a friendly error message).
  2. Routines: ADD a routine for the current user (INSERT), ADD / REMOVE an exercise in a routine
     with order, target sets and target reps (INSERT / DELETE on routine_exercise),
     view one routine with its exercises.

HOW:
  * Read data:   rows = db.query("SELECT ... WHERE x = %s", (value,))      # list of dicts
  * Change data: with db.transaction() as cur:
                     new_id = db.next_id(cur, "exercise", "exercise_id")   # IDs are NOT auto-numbered
                     cur.execute("INSERT INTO exercise (...) VALUES (%s, ...)", (new_id, ...))
  * Always pass user input as %s parameters, never build SQL with f-strings.
  * Show messages with flash("text", "ok") or flash("text", "error").
  * Current user: session.get("user_id").   Templates live in templates/.
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import db

bp = Blueprint("exercises", __name__)


@bp.route("/exercises")
def list_exercises():
    exercises = db.query(
        """SELECT e.exercise_id, e.name, e.equipment,
                  COALESCE(string_agg(m.muscle_group, ', ' ORDER BY m.muscle_group), '') AS muscle_groups
           FROM exercise e
           LEFT JOIN exercise_muscle_group m ON m.exercise_id = e.exercise_id
           GROUP BY e.exercise_id, e.name, e.equipment
           ORDER BY e.name""")
    return render_template("exercises.html", exercises=exercises)


@bp.route("/routines")
def list_routines():
    routines = db.query(
        """SELECT r.routine_id, r.name, r.creation_date,
                  COUNT(re.exercise_id) AS exercises
           FROM workout_routine r
           LEFT JOIN routine_exercise re ON re.routine_id = r.routine_id
           WHERE r.user_id = %s
           GROUP BY r.routine_id, r.name, r.creation_date
           ORDER BY r.routine_id""", (session.get("user_id"),))
    return render_template("routines.html", routines=routines)
