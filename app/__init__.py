"""
app/__init__.py — Flask application factory

"""

import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL', 'sqlite:///tasks.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    Migrate(app, db)

    
    from app import models  # noqa: F401

    # Register route blueprints 
    from app.routes.tasks import tasks_bp
    from app.routes.categories import categories_bp
    app.register_blueprint(tasks_bp)
    app.register_blueprint(categories_bp)

    return app
