"""
routes/categories.py — Category CRUD endpoints

  GET    /categories        — list all with task counts
  GET    /categories/<id>   — single category with its tasks
  POST   /categories        — create with validation
  DELETE /categories/<id>   — delete (blocked if tasks exist)
"""

from flask import Blueprint, jsonify, request

from app import db
from app.models import Category
from app.schemas import CategorySchema

categories_bp = Blueprint('categories', __name__)

category_schema = CategorySchema()


# ── GET /categories ───────────────────────────────────────────────────────────

@categories_bp.get('/categories')
def get_categories():
    categories = Category.query.all()
    return jsonify({'categories': [c.to_dict() for c in categories]}), 200


# ── GET /categories/<id> ──────────────────────────────────────────────────────

@categories_bp.get('/categories/<int:category_id>')
def get_category(category_id):
    category = db.get_or_404(Category, category_id, description='Category not found')

    # Return the category with its full task list (not just count)
    data = {
        'id':    category.id,
        'name':  category.name,
        'color': category.color,
        'tasks': [
            {
                'id':        t.id,
                'title':     t.title,
                'completed': t.completed,
            }
            for t in category.tasks
        ],
    }
    return jsonify(data), 200


# ── POST /categories ──────────────────────────────────────────────────────────

@categories_bp.post('/categories')
def create_category():
    data = request.get_json()

    errors = category_schema.validate(data)
    if errors:
        return jsonify({'errors': errors}), 400

    category_data = category_schema.load(data)

    # Business rule: name must be unique — checked against db state, not schema
    # (Same separation of concerns as lab-3: schema = shape, route = state)
    existing = Category.query.filter_by(name=category_data['name']).first()
    if existing:
        return jsonify({'errors': {'name': ['Category with this name already exists.']}}), 400

    category = Category(
        name=category_data['name'],
        color=category_data.get('color'),
    )
    db.session.add(category)
    db.session.commit()
    return jsonify(category.to_dict()), 201


# ── DELETE /categories/<id> ───────────────────────────────────────────────────

@categories_bp.delete('/categories/<int:category_id>')
def delete_category(category_id):
    category = db.get_or_404(Category, category_id, description='Category not found')

    # Business rule: cannot delete a category that still has tasks
    if category.tasks:
        return jsonify({
            'error': 'Cannot delete category with existing tasks. Move or delete tasks first.'
        }), 400

    db.session.delete(category)
    db.session.commit()
    return jsonify({'message': 'Category deleted'}), 200
