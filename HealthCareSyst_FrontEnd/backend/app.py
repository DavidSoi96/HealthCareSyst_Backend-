from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv
import os

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://user:password@localhost/healthcare_db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-string')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = False
    
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    bcrypt.init_app(app)
    CORS(app)
    
    from .models import Patient, Provider, Appointment, Encounter, Diagnosis, Prescription, User
    
    from .auth import auth_bp
    from .patients import patients_bp
    from .providers import providers_bp
    from .appointments import appointments_bp
    from .encounters import encounters_bp
    from .diagnoses import diagnoses_bp
    from .prescriptions import prescriptions_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(patients_bp, url_prefix='/patients')
    app.register_blueprint(providers_bp, url_prefix='/providers')
    app.register_blueprint(appointments_bp, url_prefix='/appointments')
    app.register_blueprint(encounters_bp, url_prefix='/encounters')
    app.register_blueprint(diagnoses_bp, url_prefix='/diagnoses')
    app.register_blueprint(prescriptions_bp, url_prefix='/prescriptions')
    
    return app
