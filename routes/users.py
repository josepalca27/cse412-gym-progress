"""JOSE: users page. INSERT (add user), DELETE (remove user), switch the current user."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import db

bp = Blueprint("users", __name__)


@bp.route("/users")
def list_users():
    users = db.query(
        """SELECT u.user_id, u.username, u.email,
                  (SELECT COUNT(*) FROM workout_session ws WHERE ws.user_id = u.user_id) AS sessions
           FROM app_user u ORDER BY u.user_id""")
    return render_template("users.html", users=users)


@bp.route("/users/select", methods=["POST"])
def select_user():
    session["user_id"] = int(request.form["user_id"])
    return redirect(request.referrer or url_for("dashboard"))


@bp.route("/users/add", methods=["POST"])
def add_user():
    username = request.form["username"].strip()
    email = request.form["email"].strip()
    if not username or not email:
        flash("Username and email are required.", "error")
        return redirect(url_for("users.list_users"))
    try:
        with db.transaction() as cur:
            new_id = db.next_id(cur, "app_user", "user_id")
            cur.execute("INSERT INTO app_user (user_id, username, email) VALUES (%s, %s, %s)",
                        (new_id, username, email))
        flash(f"User '{username}' added (id {new_id}).", "ok")
    except Exception as exc:  # e.g. duplicate username / email
        flash(f"Could not add user: {exc.diag.message_primary if hasattr(exc, 'diag') else exc}", "error")
    return redirect(url_for("users.list_users"))


@bp.route("/users/delete/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    with db.transaction() as cur:
        cur.execute("DELETE FROM app_user WHERE user_id = %s", (user_id,))
    flash(f"User {user_id} deleted (their routines, sessions and sets are deleted with them).", "ok")
    return redirect(url_for("users.list_users"))
