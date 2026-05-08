"""Admin routes — all require admin role."""

import json
from functools import wraps
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import db, User, LoginLog, DiagnosticHistory

admin_bp = Blueprint("admin", __name__)


def admin_required(f):
    """Decorator: blocks non-admin users with 403."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            return jsonify({"error": "Admin access required."}), 403
        return f(*args, **kwargs)
    return decorated


# ─── USERS ───────────────────────────────────────────────────
@admin_bp.route("/users", methods=["GET"])
@login_required
@admin_required
def get_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]})


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.username == "admin":
        return jsonify({"error": "Cannot deactivate the main admin."}), 400
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({"success": True, "is_active": user.is_active})


# ─── LOGIN LOGS ──────────────────────────────────────────────
@admin_bp.route("/logs", methods=["GET"])
@login_required
@admin_required
def get_logs():
    limit = request.args.get("limit", 100, type=int)
    logs  = LoginLog.query.order_by(LoginLog.timestamp.desc()).limit(limit).all()
    return jsonify({"logs": [l.to_dict() for l in logs]})


# ─── ALL DIAGNOSES ───────────────────────────────────────────
@admin_bp.route("/diagnoses", methods=["GET"])
@login_required
@admin_required
def get_all_diagnoses():
    records = DiagnosticHistory.query\
        .order_by(DiagnosticHistory.created_at.desc())\
        .limit(200).all()
    return jsonify({"diagnoses": [r.to_dict() for r in records]})


# ─── SYSTEM STATS ────────────────────────────────────────────
@admin_bp.route("/stats", methods=["GET"])
@login_required
@admin_required
def admin_stats():
    from sqlalchemy import func
    from datetime import date

    total_users      = User.query.count()
    total_diagnoses  = DiagnosticHistory.query.count()
    critical_cases   = DiagnosticHistory.query.filter_by(severity="critical").count()
    high_risk        = DiagnosticHistory.query.filter(
        DiagnosticHistory.severity.in_(["high", "critical"])).count()
    today_diagnoses  = DiagnosticHistory.query.filter(
        func.date(DiagnosticHistory.created_at) == date.today()).count()
    failed_logins    = LoginLog.query.filter_by(success=False).count()

    # Top diagnoses breakdown
    breakdown = db.session.query(
        DiagnosticHistory.diagnosis,
        func.count(DiagnosticHistory.id).label("count")
    ).group_by(DiagnosticHistory.diagnosis)\
     .order_by(func.count(DiagnosticHistory.id).desc())\
     .limit(10).all()

    return jsonify({
        "total_users":     total_users,
        "total_diagnoses": total_diagnoses,
        "critical_cases":  critical_cases,
        "high_risk":       high_risk,
        "today_diagnoses": today_diagnoses,
        "failed_logins":   failed_logins,
        "breakdown":       [{"diagnosis": d, "count": c} for d, c in breakdown],
    })


@admin_bp.route("/clear-history", methods=["DELETE"])
@login_required
@admin_required
def clear_all_history():
    DiagnosticHistory.query.delete()
    db.session.commit()
    return jsonify({"success": True, "message": "All diagnostic history cleared."})
