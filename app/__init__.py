"""
app/__init__.py — Flask application factory

Instead of app = Flask(__name__) at the top of a single file (like
assignment-1 and lab-4), I use a factory function. This lets the
same codebase start two different processes: the web server and
the rq worker (Docker will do this in step 8).

Pattern:
  1. Create db = SQLAlchemy() outside the factory (no app yet)
  2. Inside create_app(), configure and call db.init_app(app)
  3. Import and register blueprints (routes defined in routes/)
"""

import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# db is created here so models.py can import it without a circular import
db = SQLAlchemy()


def create_app():
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL', 'sqlite:///tasks.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    Migrate(app, db)

    # Import models so Flask-Migrate can detect them for migrations
    from app import models  # noqa: F401

    # Register route blueprints (filled in during steps 5 & 6)
    from app.routes.tasks import tasks_bp
    from app.routes.categories import categories_bp
    app.register_blueprint(tasks_bp)
    app.register_blueprint(categories_bp)

    return app
