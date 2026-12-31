
import os
from urllib.parse import quote_plus

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Flask security
    SECRET_KEY = os.environ.get('SECRET_KEY')

    # MySQL database configuration
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'smart_healthcare')

    # Encode credentials in case the password contains special characters
    encoded_user = quote_plus(MYSQL_USER)
    encoded_password = quote_plus(MYSQL_PASSWORD)

    MYSQL_URI = (
        f"mysql+pymysql://{encoded_user}:{encoded_password}"
        f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
    )

    # SQLite fallback database path
    SQLITE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'smart_healthcare.db')}"

    # Database URL: use DATABASE_URL if provided, otherwise MySQL
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or MYSQL_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Upload configuration
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {
        'png', 'jpg', 'jpeg', 'pdf', 'doc', 'docx', 'dcm'
    }

    # Reports and ML models
    REPORTS_FOLDER = os.path.join(BASE_DIR, 'reports')
    ML_MODELS_FOLDER = os.path.join(BASE_DIR, 'ml_models')

    # Email configuration
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    MAIL_DEBUG = False
    MAIL_TIMEOUT = 30
