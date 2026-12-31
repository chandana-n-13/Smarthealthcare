
import os
from dotenv import load_dotenv

# Load environment variables before importing project configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager

from config import Config
from models import db, User
from utils.notifications import mail


def create_app(config_class=Config):

    app = Flask(__name__)

    # Load application configuration
    app.config.from_object(config_class)

    # Initialize required folders
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['REPORTS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['ML_MODELS_FOLDER'], exist_ok=True)

    os.makedirs(
        os.path.join(app.config['UPLOAD_FOLDER'], 'qrcodes'),
        exist_ok=True
    )

    # Initialize extensions
    db.init_app(app)
    mail.init_app(app)

    # Initialize Flask Login
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.main import main_bp
    from routes.admin import admin_bp
    from routes.doctor import doctor_bp
    from routes.patient import patient_bp
    from routes.appointment import appointment_bp
    from routes.telemedicine import telemedicine_bp
    from routes.ai_route import ai_bp
    from routes.triage_chat import triage_bp
    from routes.payment import payment_bp
    from routes.notification import notification_bp
    from routes.feedback import feedback_bp
    from routes.reminder import reminder_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(appointment_bp)
    app.register_blueprint(telemedicine_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(triage_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(reminder_bp)

    # Global template context processor
    @app.context_processor
    def inject_global_vars():
        return {
            'app_name': 'SmartCare Telemedicine'
        }

    # Custom template filter
    @app.template_filter('format_time')
    def format_time_filter(time_str):

        if not time_str:
            return ''

        from datetime import datetime

        try:
            if 'AM' in str(time_str).upper() or 'PM' in str(time_str).upper():
                return str(time_str)

            dt = datetime.strptime(
                str(time_str).strip(),
                '%H:%M'
            )

            return dt.strftime('%I:%M %p')

        except Exception:
            try:
                dt = datetime.strptime(
                    str(time_str).strip(),
                    '%H:%M:%S'
                )

                return dt.strftime('%I:%M %p')

            except Exception:
                return str(time_str)

    # Database initialization
    with app.app_context():

        try:
            db.create_all()
            print("Database initialized successfully.")

        except Exception as e:

            # Fall back to SQLite if MySQL connection fails
            print(f"MySQL connection failed: {e}")
            print("Switching to SQLite database...")

            # Change URI before the first database connection
            app.config['SQLALCHEMY_DATABASE_URI'] = (
                app.config['SQLITE_URI']
            )

            # Recreate the engine with the SQLite configuration
            db.engine.dispose()
            db.session.remove()

            # SQLAlchemy engines are cached after first access.
            # Clear the cached engine so the new URI is used.
            db.engines.pop(app, None)

            db.create_all()

            print("SQLite database initialized successfully.")

    return app


# Run application
if __name__ == '__main__':

    app = create_app()

    print("==================================================")
    print(" Starting SmartCare Health & Telemedicine Server ")
    print(" Access App at: http://127.0.0.1:5000")
    print("==================================================")

    app.run(
        debug=True,
        use_reloader=False,
        host='127.0.0.1',
        port=5000
    )
