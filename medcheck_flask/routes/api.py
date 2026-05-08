"""
API routes — diagnosis, history, stats.
Imports call_groq from groq_client (NOT from app) to avoid circular imports.
"""
import json
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, DiagnosticHistory, SymptomChecker, ImageScanner, KnowledgeBase
from groq_client import call_groq          # <-- fixed import

api_bp = Blueprint("api", __name__)

_symptom_checker = SymptomChecker()
_image_scanner   = ImageScanner()
_knowledge_base  = KnowledgeBase()


@api_bp.route("/analyze/symptoms", methods=["POST"])
@login_required
def analyze_symptoms():
    data     = request.get_json()
    symptoms = data.get("symptoms", [])
    if not symptoms:
        return jsonify({"error": "No symptoms provided."}), 400

    # 1. Try local Knowledge Base first (fast, no API quota used)
    kb_result = _knowledge_base.lookup(symptoms)
    if kb_result:
        result = kb_result
        source = "knowledge_base"
    else:
        # 2. Fall back to Groq AI
        try:
            prompt_data = _symptom_checker.analyze({
                "symptoms": symptoms,
                "patient_info": {
                    "age":    data.get("age", "unknown"),
                    "gender": data.get("gender", "unknown"),
                },
            })
            result = call_groq(prompt_data["prompt"])
            source = "groq_api"
        except Exception as e:
            return jsonify({"error": f"AI service unavailable: {str(e)}"}), 503

    record = DiagnosticHistory(
        user_id    = current_user.id,
        symptoms   = json.dumps(symptoms),
        diagnosis  = result.get("primary_diagnosis", "Unknown"),
        severity   = result.get("severity", "unknown"),
        confidence = result.get("confidence", 0),
        full_result= json.dumps(result),
        source     = source,
    )
    db.session.add(record)
    db.session.commit()

    result["record_id"] = record.id
    result["source"]    = source
    result.setdefault("disclaimer", "For informational purposes only. Always consult a licensed medical professional.")
    return jsonify({"success": True, "result": result})


@api_bp.route("/analyze/image", methods=["POST"])
@login_required
def analyze_image():
    data        = request.get_json()
    description = data.get("image_description", "skin condition or rash")
    symptoms    = data.get("symptoms", [])
    try:
        prompt_data = _image_scanner.analyze({"image_description": description, "symptoms": symptoms})
        result = call_groq(prompt_data["prompt"])
        source = "groq_api_image"
    except Exception as e:
        return jsonify({"error": f"Image AI unavailable: {str(e)}"}), 503

    record = DiagnosticHistory(
        user_id    = current_user.id,
        symptoms   = json.dumps(symptoms + [f"IMAGE: {description}"]),
        diagnosis  = str(result.get("possible_conditions", ["Unknown"])[0]),
        severity   = result.get("severity", "unknown"),
        confidence = result.get("confidence", 0),
        full_result= json.dumps(result),
        source     = source,
    )
    db.session.add(record)
    db.session.commit()
    return jsonify({"success": True, "result": result})


@api_bp.route("/history", methods=["GET"])
@login_required
def get_history():
    records = DiagnosticHistory.query\
        .filter_by(user_id=current_user.id)\
        .order_by(DiagnosticHistory.created_at.desc())\
        .limit(50).all()
    return jsonify({"history": [r.to_dict() for r in records]})


@api_bp.route("/history/<int:record_id>", methods=["GET"])
@login_required
def get_record(record_id):
    record = DiagnosticHistory.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()
    data = record.to_dict()
    data["full_result"] = json.loads(record.full_result or "{}")
    return jsonify(data)


@api_bp.route("/history/<int:record_id>", methods=["DELETE"])
@login_required
def delete_record(record_id):
    record = DiagnosticHistory.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()
    db.session.delete(record)
    db.session.commit()
    return jsonify({"success": True})


@api_bp.route("/stats", methods=["GET"])
@login_required
def get_stats():
    from datetime import date
    from sqlalchemy import func
    total = DiagnosticHistory.query.filter_by(user_id=current_user.id).count()
    today = DiagnosticHistory.query.filter(
        DiagnosticHistory.user_id == current_user.id,
        func.date(DiagnosticHistory.created_at) == date.today()
    ).count()
    high_risk = DiagnosticHistory.query.filter(
        DiagnosticHistory.user_id == current_user.id,
        DiagnosticHistory.severity.in_(["high", "critical"])
    ).count()
    return jsonify({"total_checks": total, "today": today, "high_risk": high_risk})
