"""
MedCheck AI — app.py  (circular-import-free)
"""
import os
from datetime import timedelta
from flask import Flask
from flask_login import LoginManager
from flask_cors import CORS
from dotenv import load_dotenv
from models import db, bcrypt, User

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"]                     = os.getenv("SECRET_KEY", "dev-secret-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"]        = os.getenv("DATABASE_URL", "sqlite:///medcheck.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SESSION_COOKIE_HTTPONLY"]        = True
    app.config["SESSION_COOKIE_SAMESITE"]        = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"]     = timedelta(hours=8)

    db.init_app(app)
    bcrypt.init_app(app)
    CORS(app, supports_credentials=True)

    login_manager = LoginManager(app)
    login_manager.login_view = "auth.login_page"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Import blueprints INSIDE factory to avoid circular imports
    from routes.auth  import auth_bp
    from routes.api   import api_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp,   url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    with app.app_context():
        db.create_all()
        _seed_users()

    return app

def _seed_users():
    if User.query.count() == 0:
        admin = User(username="admin", email="admin@medcheck.ai", role="admin")
        admin.set_password("admin123")
        patient = User(username="user", email="user@medcheck.ai", role="patient")
        patient.set_password("user123")
        db.session.add_all([admin, patient])
        db.session.commit()
        print("Seeded: admin/admin123  and  user/user123")

app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG","false").lower()=="true", port=5000)
