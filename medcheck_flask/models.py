"""
MedCheck AI — models.py
========================
OOP Pillars demonstrated:
  Abstraction   → AIService (ABC base class)
  Inheritance   → User → Admin / Patient
  Encapsulation → Private attrs + @property decorators
  Polymorphism  → analyze() behaves differently per subclass
"""

from abc import ABC, abstractmethod
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import UserMixin

db     = SQLAlchemy()
bcrypt = Bcrypt()


# ─────────────────────────────────────────────────────────────
# ABSTRACTION — Abstract Base Class for all AI services
# ─────────────────────────────────────────────────────────────
class AIService(ABC):
    """
    Abstract base class enforcing a contract:
    every AI service MUST implement analyze().
    You cannot instantiate AIService directly.
    """

    def __init__(self, model_name: str):
        self._model_name  = model_name          # encapsulated
        self._call_count  = 0                   # encapsulated

    @property
    def model_name(self):
        return self._model_name

    @property
    def call_count(self):
        return self._call_count

    @abstractmethod
    def analyze(self, input_data: dict) -> dict:
        """Must be overridden by every subclass."""
        pass

    def _increment_calls(self):
        """Protected helper — internal tracking."""
        self._call_count += 1


# ─────────────────────────────────────────────────────────────
# POLYMORPHISM — Two concrete AI services, same interface
# ─────────────────────────────────────────────────────────────
class SymptomChecker(AIService):
    """
    Analyzes a list of symptom strings via Groq LLM.
    analyze() — polymorphic: builds a symptom-focused prompt.
    """

    def __init__(self):
        super().__init__("llama-3.3-70b-versatile")

    def analyze(self, input_data: dict) -> dict:
        """
        input_data = { "symptoms": [...], "patient_info": {...} }
        Returns structured diagnosis dict.
        """
        self._increment_calls()
        symptoms = input_data.get("symptoms", [])
        patient  = input_data.get("patient_info", {})

        prompt = f"""You are a medical AI assistant. A patient reports these symptoms: {', '.join(symptoms)}.
Patient info: Age {patient.get('age','unknown')}, Gender {patient.get('gender','unknown')}.

Respond ONLY with valid JSON (no markdown, no extra text):
{{
  "primary_diagnosis": "condition name",
  "confidence": 0-100,
  "severity": "low|medium|high|critical",
  "description": "brief description",
  "recommendations": ["rec1","rec2","rec3"],
  "alternatives": ["alt1","alt2"],
  "see_doctor": true/false,
  "emergency": true/false,
  "disclaimer": "This is informational only."
}}"""
        return {"prompt": prompt, "type": "symptom"}


class ImageScanner(AIService):
    """
    Analyzes a base64 image of a symptom (rash, swelling, etc.)
    analyze() — polymorphic: builds an image-focused prompt.
    """

    def __init__(self):
        super().__init__("llama-3.3-70b-versatile")

    def analyze(self, input_data: dict) -> dict:
        """
        input_data = { "image_description": "...", "symptoms": [...] }
        Returns visual analysis dict.
        """
        self._increment_calls()
        desc     = input_data.get("image_description", "uploaded image")
        symptoms = input_data.get("symptoms", [])

        prompt = f"""You are a medical AI assistant analyzing a visual symptom: {desc}.
Additional reported symptoms: {', '.join(symptoms) if symptoms else 'none'}.

Respond ONLY with valid JSON:
{{
  "visual_findings": "what the image suggests",
  "possible_conditions": ["cond1","cond2"],
  "confidence": 0-100,
  "severity": "low|medium|high|critical",
  "recommendations": ["rec1","rec2"],
  "see_doctor": true/false,
  "emergency": true/false
}}"""
        return {"prompt": prompt, "type": "image"}


# ─────────────────────────────────────────────────────────────
# KNOWLEDGE BASE — Local dictionary lookup (no API needed)
# ─────────────────────────────────────────────────────────────
class KnowledgeBase:
    """
    Rule-based fallback. Checks common symptom patterns
    before hitting the Groq API (saves quota + latency).
    """

    _RULES = {
        frozenset(["fever", "cough", "body_aches", "chills"]): {
            "primary_diagnosis": "Influenza (Flu)",
            "confidence": 88, "severity": "medium",
            "description": "A contagious respiratory illness caused by influenza viruses.",
            "recommendations": ["Rest and hydrate","Take antipyretics","Avoid spreading to others","See doctor if worsening"],
            "alternatives": ["Common Cold", "COVID-19"],
            "see_doctor": True, "emergency": False,
        },
        frozenset(["chest_pain", "shortness_breath"]): {
            "primary_diagnosis": "Possible Cardiac Event",
            "confidence": 75, "severity": "critical",
            "description": "🚨 These symptoms may indicate a heart attack or severe respiratory emergency.",
            "recommendations": ["CALL 911 IMMEDIATELY","Do not drive yourself","Chew aspirin if not allergic","Stay calm and rest"],
            "alternatives": ["Angina", "Panic Attack"],
            "see_doctor": True, "emergency": True,
        },
        frozenset(["fever", "stiff_neck", "sensitivity_light"]): {
            "primary_diagnosis": "Possible Meningitis",
            "confidence": 82, "severity": "critical",
            "description": "🚨 MEDICAL EMERGENCY: Inflammation of brain/spinal cord membranes.",
            "recommendations": ["CALL 911 IMMEDIATELY","Do not eat or drink","Keep still","Emergency room only"],
            "alternatives": ["Severe Migraine", "Encephalitis"],
            "see_doctor": True, "emergency": True,
        },
        frozenset(["fever", "cough", "loss_taste_smell"]): {
            "primary_diagnosis": "COVID-19",
            "confidence": 85, "severity": "medium",
            "description": "Coronavirus disease. Loss of taste/smell is a hallmark symptom.",
            "recommendations": ["Get tested immediately","Self-isolate 5+ days","Monitor oxygen levels","Seek help if breathing worsens"],
            "alternatives": ["Influenza", "Strep Throat"],
            "see_doctor": True, "emergency": False,
        },
        frozenset(["nausea", "vomiting", "diarrhea", "stomach_pain"]): {
            "primary_diagnosis": "Gastroenteritis",
            "confidence": 90, "severity": "medium",
            "description": "Stomach flu — viral or bacterial inflammation of the gut.",
            "recommendations": ["Sip clear fluids","BRAT diet","Avoid dairy and caffeine","Rest"],
            "alternatives": ["Food Poisoning", "IBS Flare"],
            "see_doctor": False, "emergency": False,
        },
        frozenset(["painful_urination", "frequent_urination"]): {
            "primary_diagnosis": "Urinary Tract Infection (UTI)",
            "confidence": 92, "severity": "medium",
            "description": "Bacterial infection of the urinary system.",
            "recommendations": ["See a doctor for antibiotics","Drink plenty of water","Avoid caffeine","Complete full antibiotic course"],
            "alternatives": ["Kidney Stones", "Bladder Irritation"],
            "see_doctor": True, "emergency": False,
        },
        frozenset(["rash", "itching", "eye_redness"]): {
            "primary_diagnosis": "Allergic Reaction",
            "confidence": 85, "severity": "low",
            "description": "Immune response to an allergen — pollen, food, or contact.",
            "recommendations": ["Take antihistamines","Identify and avoid the allergen","Cool compress on rash","Seek help if throat swells"],
            "alternatives": ["Eczema", "Contact Dermatitis"],
            "see_doctor": False, "emergency": False,
        },
        frozenset(["jaundice", "fatigue", "dark_urine"]): {
            "primary_diagnosis": "Hepatitis",
            "confidence": 87, "severity": "high",
            "description": "Liver inflammation — requires urgent blood tests.",
            "recommendations": ["See doctor immediately","Avoid alcohol completely","Rest and maintain nutrition","Follow antiviral treatment"],
            "alternatives": ["Gallbladder Disease", "Liver Cirrhosis"],
            "see_doctor": True, "emergency": False,
        },
    }

    def lookup(self, symptoms: list) -> dict | None:
        """
        Check if selected symptoms match a known rule.
        Returns match if >= 60% of rule symptoms are present.
        """
        symptom_set = frozenset(symptoms)
        best_match  = None
        best_score  = 0.0

        for rule_symptoms, diagnosis in self._RULES.items():
            overlap = len(rule_symptoms & symptom_set)
            score   = overlap / len(rule_symptoms)
            if score >= 0.60 and score > best_score:
                best_score = score
                best_match = {
                    **diagnosis,
                    "confidence": int(diagnosis["confidence"] * score),
                    "matched_symptoms": list(rule_symptoms & symptom_set),
                    "source": "knowledge_base",
                }

        return best_match


# ─────────────────────────────────────────────────────────────
# DATABASE MODELS
# ─────────────────────────────────────────────────────────────

# INHERITANCE — User base → Admin / Patient subclasses
class User(UserMixin, db.Model):
    """
    Base user model. Admin and Patient inherit from this.
    Encapsulation: password is NEVER stored raw — only hash.
    """
    __tablename__ = "users"

    id         = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(80), unique=True, nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    _password_hash = db.Column("password_hash", db.String(255), nullable=False)
    role       = db.Column(db.String(20), nullable=False, default="patient")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active  = db.Column(db.Boolean, default=True)

    # Relationships
    login_logs = db.relationship("LoginLog",         backref="user", lazy=True, cascade="all,delete")
    diagnoses  = db.relationship("DiagnosticHistory", backref="user", lazy=True, cascade="all,delete")

    # ENCAPSULATION — @property hides raw password field
    @property
    def password(self):
        raise AttributeError("Password is write-only. Use set_password().")

    def set_password(self, raw_password: str):
        self._password_hash = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        return bcrypt.check_password_hash(self._password_hash, raw_password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
        }

    def __repr__(self):
        return f"<User {self.username} [{self.role}]>"


# INHERITANCE — Admin is a User with extra permissions
class Admin(User):
    """Admin subclass — inherits all User fields + adds admin-only methods."""

    __mapper_args__ = {"polymorphic_identity": "admin"}

    def get_all_users(self):
        return User.query.all()

    def get_audit_logs(self, limit=100):
        return LoginLog.query.order_by(LoginLog.timestamp.desc()).limit(limit).all()

    def get_all_diagnoses(self):
        return DiagnosticHistory.query.order_by(DiagnosticHistory.created_at.desc()).all()


# INHERITANCE — Patient is a User with medical history
class Patient(User):
    """Patient subclass — inherits all User fields + patient-only methods."""

    __mapper_args__ = {"polymorphic_identity": "patient"}

    def get_my_history(self):
        return DiagnosticHistory.query.filter_by(user_id=self.id)\
               .order_by(DiagnosticHistory.created_at.desc()).all()

    def get_history_count(self):
        return DiagnosticHistory.query.filter_by(user_id=self.id).count()


class LoginLog(db.Model):
    """Tracks every login attempt — success or failure."""
    __tablename__ = "login_logs"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    username   = db.Column(db.String(80))
    ip_address = db.Column(db.String(50))
    success    = db.Column(db.Boolean, default=False)
    timestamp  = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "ip_address": self.ip_address,
            "success": self.success,
            "timestamp": self.timestamp.isoformat(),
        }


class DiagnosticHistory(db.Model):
    """Stores every AI diagnosis result for a user."""
    __tablename__ = "diagnostic_history"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    symptoms   = db.Column(db.Text,    nullable=False)   # JSON string
    diagnosis  = db.Column(db.String(200))
    severity   = db.Column(db.String(50))
    confidence = db.Column(db.Integer)
    full_result= db.Column(db.Text)                      # full JSON from AI
    source     = db.Column(db.String(50), default="groq_api")  # or knowledge_base
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "symptoms": self.symptoms,
            "diagnosis": self.diagnosis,
            "severity": self.severity,
            "confidence": self.confidence,
            "source": self.source,
            "created_at": self.created_at.isoformat(),
        }
