from flask import Blueprint, request
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Category
from app.schemas import CategorySchema

categories_bp = Blueprint("categories", __name__)

@categories_bp.get('/categories')
def list_categories():
    categories = Category.query.all()
    return {"categories": [cat.to_dict_with_count() for cat in categories]}

@categories_bp.get('/categories/<int:category_id>')
def get_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        return {"error": "Category not found"}, 404
    return category.to_dict_with_tasks()

@categories_bp.post('/categories')
def create_category():
    schema = CategorySchema()

    try:
        data = schema.load(request.get_json() or {})
    except ValidationError as err:
        return {"errors": err.messages}, 400

    new_category = Category(
        name=data["name"].strip(),
        color=data.get("color")
    )

    try:
        db.session.add(new_category)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"errors": {"name": ["Category with this name already exists."]}}, 400

    return new_category.to_dict(), 201

@categories_bp.delete('/categories/<int:category_id>')
def delete_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        return {"error": "Category not found"}, 404

    if category.tasks:
        return {"error": "Cannot delete category with existing tasks. Move or delete tasks first."}, 400

    db.session.delete(category)
    db.session.commit()
    return {"message": "Category deleted"}
