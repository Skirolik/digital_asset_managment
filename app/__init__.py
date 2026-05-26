from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from dotenv import load_dotenv
import os
from flask_socketio import SocketIO
from flask_jwt_extended import JWTManager
from sqlalchemy import text
import logging

load_dotenv()
db=SQLAlchemy()
socketio=SocketIO(cors_allowed_origins="*")

def create_app():
    load_dotenv()

    flask_app=Flask(__name__)

    flask_app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
    flask_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    flask_app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "your-default-secret-key")
    flask_app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "jwt-secret")
    print("ENV STORAGE_TYPE:", os.getenv("STORAGE_TYPE"))
    flask_app.config["STORAGE_TYPE"] = os.getenv("STORAGE_TYPE", "s3")
    print("APP STORAGE_TYPE:", flask_app.config["STORAGE_TYPE"])
    logging.warning(f"STORAGE_TYPE = {flask_app.config['STORAGE_TYPE']}")
    flask_app.config["S3_BUCKET"] = os.getenv("S3_BUCKET", "")
    flask_app.config["UPLOAD_FOLDER"] = "uploads/documents"

    print("Database_url", flask_app.config["SQLALCHEMY_DATABASE_URI"])

    db.init_app(flask_app)
    socketio.init_app(flask_app)
    JWTManager(flask_app)

    CORS(flask_app, resources={r"/api/*": {
        "origins": ["http://localhost:5173"]}})

    import app.user_management.models
    import app.assignment.models
    import app.notification.models
    import app.clients.models

    with flask_app.app_context():
        engine=db.engine

        with engine.begin() as conn:
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS users"))
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS assignments"))
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS notifications"))
            conn.execute(text("CREATE SCHEMA IF NOT EXISTS clients"))

        db.create_all()

    from app.user_management.routes import user_bp
    from app.assignment.routes import assignment_bp
    from app.notification.routes import notification_bp
    from app.clients.routes import client_bp

    flask_app.register_blueprint(user_bp)
    flask_app.register_blueprint(assignment_bp)
    flask_app.register_blueprint(notification_bp)
    flask_app.register_blueprint(client_bp)



    return flask_app

from app import socket_handlers