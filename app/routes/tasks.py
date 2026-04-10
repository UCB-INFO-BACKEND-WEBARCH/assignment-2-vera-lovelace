"""
routes/tasks.py — Task CRUD endpoints

Five endpoints:
  GET    /tasks          — list all (with optional ?completed= filter)
  GET    /tasks/<id>     — single task
  POST   /tasks          — create with validation + optional background job
  PUT    /tasks/<id>     — partial update with validation
  DELETE /tasks/<id>     — delete
"""

import os
from datetime import datetime, timezone, timedelta

from flask import Blueprint, jsonify, request
from redis import Redis
from rq import Queue

from app import db
from app.models import Task, Category
from app.schemas import TaskSchema, TaskUpdateSchema
from app.jobs import send_due_date_notification

tasks_bp = Blueprint('tasks', __name__)

task_schema        = TaskSchema()
task_update_schema = TaskUpdateSchema()

# Redis connection — same pattern as week-8 in-class exploration
redis_conn = Redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379'))
q          = Queue(connection=redis_conn)


# ── GET /tasks ────────────────────────────────────────────────────────────────

@tasks_bp.get('/tasks')
def get_tasks():
    # Start with all tasks — same filter pattern you used in lab-4:
    #   query = TodoModel.query
    #   if status: query = query.filter_by(status=status)
    query = Task.query

    completed_param = request.args.get('completed')
    if completed_param is not None:
        # Query string is always a string; convert "true"/"false" to bool
        if completed_param.lower() == 'true':
            query = query.filter_by(completed=True)
        elif completed_param.lower() == 'false':
            query = query.filter_by(completed=False)

    tasks = query.all()
    return jsonify({'tasks': [t.to_dict() for t in tasks]}), 200


# ── GET /tasks/<id> ───────────────────────────────────────────────────────────

@tasks_bp.get('/tasks/<int:task_id>')
def get_task(task_id):
    # db.get_or_404 — same as lab-4's db.get_or_404(TodoModel, todo_id)
    task = db.get_or_404(Task, task_id, description='Task not found')
    return jsonify(task.to_dict()), 200


# ── POST /tasks ───────────────────────────────────────────────────────────────

@tasks_bp.post('/tasks')
def create_task():
    data = request.get_json()

    # Validate input with Marshmallow — same pattern as lab-3:
    #   errors = schema.validate(data)
    #   if errors: return 400
    errors = task_schema.validate(data)
    if errors:
        return jsonify({'errors': errors}), 400

    task_data = task_schema.load(data)

    # If category_id is provided, make sure that category actually exists
    if task_data.get('category_id'):
        category = db.session.get(Category, task_data['category_id'])
        if not category:
            return jsonify({'errors': {'category_id': ['Category not found.']}}), 400

    task = Task(
        title=task_data['title'],
        description=task_data.get('description'),
        completed=task_data.get('completed', False),
        due_date=task_data.get('due_date'),
        category_id=task_data.get('category_id'),
    )

    # Same db pattern as lab-4: add → commit
    db.session.add(task)
    db.session.commit()

    # Queue background notification if due_date is within 24 hours
    notification_queued = _maybe_queue_notification(task)

    response = task.to_dict()
    response['notification_queued'] = notification_queued
    return jsonify({'task': response}), 201


# ── PUT /tasks/<id> ───────────────────────────────────────────────────────────

@tasks_bp.put('/tasks/<int:task_id>')
def update_task(task_id):
    task = db.get_or_404(Task, task_id, description='Task not found')
    data = request.get_json()

    # TaskUpdateSchema — all fields optional, so partial updates work
    errors = task_update_schema.validate(data)
    if errors:
        return jsonify({'errors': errors}), 400

    task_data = task_update_schema.load(data)

    if 'category_id' in task_data and task_data['category_id'] is not None:
        category = db.session.get(Category, task_data['category_id'])
        if not category:
            return jsonify({'errors': {'category_id': ['Category not found.']}}), 400

    # setattr loop — same as lab-4's update pattern:
    #   for field in [...]: if field in data: setattr(todo, field, data[field])
    for field, value in task_data.items():
        setattr(task, field, value)

    db.session.commit()
    return jsonify(task.to_dict()), 200


# ── DELETE /tasks/<id> ────────────────────────────────────────────────────────

@tasks_bp.delete('/tasks/<int:task_id>')
def delete_task(task_id):
    task = db.get_or_404(Task, task_id, description='Task not found')
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'Task deleted'}), 200


# ── Helper: notification logic ────────────────────────────────────────────────

def _maybe_queue_notification(task):
    """Return True and enqueue a job if the due_date is within 24 hours."""
    if not task.due_date:
        return False

    now = datetime.now(timezone.utc)
    # Make due_date timezone-aware if it came in without tzinfo
    due = task.due_date.replace(tzinfo=timezone.utc) \
          if task.due_date.tzinfo is None else task.due_date

    if now < due < now + timedelta(hours=24):
        q.enqueue(send_due_date_notification, task.title)
        return True

    return False
