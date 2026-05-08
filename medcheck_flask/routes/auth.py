"""Auth routes — login, logout, register."""

from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, LoginLog

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
@auth_bp.route("/login")
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    return render_template("login.html")


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", user=current_user)


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    data       = request.get_json()
    username   = data.get("username", "").strip()
    password   = data.get("password", "")
    ip_address = request.remote_addr

    user = User.query.filter_by(username=username).first()

    # Log the attempt
    log = LoginLog(
        username=username,
        ip_address=ip_address,
        success=False,
        user_id=user.id if user else None,
    )

    if not user or not user.check_password(password):
        db.session.add(log)
        db.session.commit()
        return jsonify({"success": False, "error": "Invalid username or password."}), 401

    if not user.is_active:
        return jsonify({"success": False, "error": "Account is deactivated."}), 403

    log.success = True
    db.session.add(log)
    db.session.commit()

    login_user(user, remember=True)

    return jsonify({
        "success": True,
        "user": {
            "id":       user.id,
            "username": user.username,
            "role":     user.role,
            "email":    user.email,
        }
    })


@auth_bp.route("/api/auth/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"success": True})


@auth_bp.route("/api/auth/me", methods=["GET"])
@login_required
def me():
    return jsonify({"user": current_user.to_dict()})


@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    """Self-registration for patient accounts only."""
    data     = request.get_json()
    username = data.get("username", "").strip()
    email    = data.get("email",    "").strip()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({"success": False, "error": "All fields required."}), 400

    if len(password) < 6:
        return jsonify({"success": False, "error": "Password must be at least 6 characters."}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"success": False, "error": "Username already taken."}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "error": "Email already registered."}), 409

    user = User(username=username, email=email, role="patient")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({"success": True, "message": "Account created. You can now log in."})
