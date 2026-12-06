"""BRANDON: exercises + routines pages.
"""
import psycopg2.errors
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import db

bp = Blueprint("exercises", __name__)


# ---------- helpers ----------

def _parse_groups(raw):
    """'Chest, Triceps' -> ['Chest', 'Triceps'] (blanks and duplicates removed)."""
    seen = []
    for g in raw.split(","):
        g = g.strip()
        if g and g not in seen:
            seen.append(g)
    return seen


def _owns_routine(routine_id):
    rows = db.query("SELECT 1 FROM workout_routine WHERE routine_id = %s AND user_id = %s",
                    (routine_id, session.get("user_id")))
    return bool(rows)


# ---------- Exercises ----------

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


@bp.route("/exercises/search")
def search_exercises():
    q = request.args.get("q", "").strip()
    exercises = db.query(
        """SELECT e.exercise_id, e.name, e.equipment,
                  COALESCE(string_agg(m.muscle_group, ', ' ORDER BY m.muscle_group), '') AS muscle_groups
           FROM exercise e
           LEFT JOIN exercise_muscle_group m ON m.exercise_id = e.exercise_id
           WHERE e.name ILIKE %s
           GROUP BY e.exercise_id, e.name, e.equipment
           ORDER BY e.name""", (f"%{q}%",))
    return render_template("exercises.html", exercises=exercises, q=q)


@bp.route("/exercises/add", methods=["GET", "POST"])
def add_exercise():
    if request.method == "POST":
        name = request.form["name"].strip()
        equipment = request.form.get("equipment", "").strip() or None
        groups = _parse_groups(request.form.get("muscle_groups", ""))
        if not name:
            flash("Name is required.", "error")
            return render_template("exercise_form.html", exercise=None)
        with db.transaction() as cur:
            new_id = db.next_id(cur, "exercise", "exercise_id")
            cur.execute("INSERT INTO exercise (exercise_id, name, equipment) VALUES (%s, %s, %s)",
                        (new_id, name, equipment))
            for g in groups:
                cur.execute("INSERT INTO exercise_muscle_group (exercise_id, muscle_group) VALUES (%s, %s)",
                            (new_id, g))
        flash("Exercise added.", "ok")
        return redirect(url_for("exercises.list_exercises"))
    return render_template("exercise_form.html", exercise=None)


@bp.route("/exercises/<int:exercise_id>/edit", methods=["GET", "POST"])
def edit_exercise(exercise_id):
    rows = db.query(
        """SELECT e.exercise_id, e.name, e.equipment,
                  COALESCE(string_agg(m.muscle_group, ', ' ORDER BY m.muscle_group), '') AS muscle_groups
           FROM exercise e
           LEFT JOIN exercise_muscle_group m ON m.exercise_id = e.exercise_id
           WHERE e.exercise_id = %s
           GROUP BY e.exercise_id, e.name, e.equipment""", (exercise_id,))
    if not rows:
        flash("Exercise not found.", "error")
        return redirect(url_for("exercises.list_exercises"))

    if request.method == "POST":
        name = request.form["name"].strip()
        equipment = request.form.get("equipment", "").strip() or None
        groups = _parse_groups(request.form.get("muscle_groups", ""))
        if not name:
            flash("Name is required.", "error")
            return render_template("exercise_form.html", exercise=rows[0])
        with db.transaction() as cur:
            cur.execute("UPDATE exercise SET name = %s, equipment = %s WHERE exercise_id = %s",
                        (name, equipment, exercise_id))
            cur.execute(
                "DELETE FROM exercise_muscle_group WHERE exercise_id = %s", (exercise_id,))
            for g in groups:
                cur.execute("INSERT INTO exercise_muscle_group (exercise_id, muscle_group) VALUES (%s, %s)",
                            (exercise_id, g))
        flash("Exercise updated.", "ok")
        return redirect(url_for("exercises.list_exercises"))

    return render_template("exercise_form.html", exercise=rows[0])


@bp.route("/exercises/<int:exercise_id>/delete", methods=["POST"])
def delete_exercise(exercise_id):
    try:
        with db.transaction() as cur:
            # exercise_muscle_group and routine_exercise rows cascade automatically
            cur.execute(
                "DELETE FROM exercise WHERE exercise_id = %s", (exercise_id,))
        flash("Exercise deleted.", "ok")
    except psycopg2.errors.ForeignKeyViolation:
        flash("This exercise has logged workout sets and can't be deleted.", "error")
    return redirect(url_for("exercises.list_exercises"))


# ---------- Routines ----------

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


@bp.route("/routines/add", methods=["POST"])
def add_routine():
    name = request.form["name"].strip()
    if not name:
        flash("Routine name is required.", "error")
        return redirect(url_for("exercises.list_routines"))
    with db.transaction() as cur:
        new_id = db.next_id(cur, "workout_routine", "routine_id")
        cur.execute("""INSERT INTO workout_routine (routine_id, name, creation_date, user_id)
                       VALUES (%s, %s, CURRENT_DATE, %s)""",
                    (new_id, name, session.get("user_id")))
    flash("Routine created.", "ok")
    return redirect(url_for("exercises.view_routine", routine_id=new_id))


@bp.route("/routines/<int:routine_id>")
def view_routine(routine_id):
    routine = db.query("SELECT * FROM workout_routine WHERE routine_id = %s AND user_id = %s",
                       (routine_id, session.get("user_id")))
    if not routine:
        flash("Routine not found.", "error")
        return redirect(url_for("exercises.list_routines"))
    items = db.query(
        """SELECT re.exercise_id, e.name, re.exercise_order, re.target_sets, re.target_reps
           FROM routine_exercise re JOIN exercise e ON e.exercise_id = re.exercise_id
           WHERE re.routine_id = %s ORDER BY re.exercise_order""", (routine_id,))
    all_exercises = db.query(
        "SELECT exercise_id, name FROM exercise ORDER BY name")
    return render_template("routine_detail.html", routine=routine[0], items=items,
                           all_exercises=all_exercises)


@bp.route("/routines/<int:routine_id>/add_exercise", methods=["POST"])
def add_routine_exercise(routine_id):
    if not _owns_routine(routine_id):
        flash("Routine not found.", "error")
        return redirect(url_for("exercises.list_routines"))
    try:
        with db.transaction() as cur:
            cur.execute("""INSERT INTO routine_exercise
                           (routine_id, exercise_id, exercise_order, target_sets, target_reps)
                           VALUES (%s, %s, %s, %s, %s)""",
                        (routine_id, int(request.form["exercise_id"]),
                         int(request.form["exercise_order"]),
                         int(request.form["target_sets"]), int(request.form["target_reps"])))
        flash("Exercise added to routine.", "ok")
    except psycopg2.errors.UniqueViolation:
        flash("That exercise is already in this routine.", "error")
    except psycopg2.errors.CheckViolation:
        flash("Order, sets and reps must be greater than 0.", "error")
    except ValueError:
        flash("Order, sets and reps must be numbers.", "error")
    return redirect(url_for("exercises.view_routine", routine_id=routine_id))


@bp.route("/routines/<int:routine_id>/remove_exercise/<int:exercise_id>", methods=["POST"])
def remove_routine_exercise(routine_id, exercise_id):
    if not _owns_routine(routine_id):
        flash("Routine not found.", "error")
        return redirect(url_for("exercises.list_routines"))
    with db.transaction() as cur:
        cur.execute("DELETE FROM routine_exercise WHERE routine_id = %s AND exercise_id = %s",
                    (routine_id, exercise_id))
    flash("Exercise removed from routine.", "ok")
    return redirect(url_for("exercises.view_routine", routine_id=routine_id))


@bp.route("/routines/<int:routine_id>/delete", methods=["POST"])
def delete_routine(routine_id):
    if not _owns_routine(routine_id):
        flash("Routine not found.", "error")
        return redirect(url_for("exercises.list_routines"))
    with db.transaction() as cur:
        cur.execute(
            "DELETE FROM workout_routine WHERE routine_id = %s", (routine_id,))
    flash("Routine deleted.", "ok")
    return redirect(url_for("exercises.list_routines"))
