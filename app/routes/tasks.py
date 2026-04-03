import os
from datetime import datetime, timezone, timedelta
from flask import Blueprint, request
from marshmallow import ValidationError
from redis import Redis
from rq import Queue

from app import db
from app.models import Task, Category
from app.schemas import CreateTaskSchema, TaskSchema
from app.jobs import send_due_date_notification


tasks_bp = Blueprint("tasks", __name__)


def get_redis_queue():
    redis_conn = Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
    return Queue(connection=redis_conn)


def should_notify(due_date):
    if due_date is None:
        return False
    now = datetime.now(timezone.utc)
    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)
    return now < due_date <= now + timedelta(hours=24)


@tasks_bp.get('/tasks')
def list_tasks():
    query = Task.query
    completed = request.args.get("completed")

    if completed is not None:
        if completed.lower() == "true":
            query = query.filter_by(completed=True)
        elif completed.lower() == "false":
            query = query.filter_by(completed=False)

    all_tasks = query.all()
    return {"tasks": [task.to_dict() for task in all_tasks]}


@tasks_bp.get('/tasks/<int:task_id>')
def get_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return {"error": "Task not found"}, 404
    return task.to_dict()


@tasks_bp.post('/tasks')
def create_task():
    schema = CreateTaskSchema()

    try:
        data = schema.load(request.get_json() or {})
    except ValidationError as err:
        return {"errors": err.messages}, 400

    category_id = data.get("category_id")
    if category_id is not None and db.session.get(Category, category_id) is None:
        return {"errors": {"category_id": ["Category not found."]}}, 400

    new_task = Task(
        title=data["title"].strip(),
        description=data.get("description"),
        completed=False,
        due_date=data.get("due_date"),
        category_id=category_id,
    )

    db.session.add(new_task)
    db.session.commit()

    notification_queued = False
    if should_notify(new_task.due_date):
        try:
            q = get_redis_queue()
            q.enqueue(send_due_date_notification, new_task.id, new_task.title)
            notification_queued = True
        except Exception:
            notification_queued = False

    return {"task": new_task.to_dict(), "notification_queued": notification_queued}, 201


@tasks_bp.put('/tasks/<int:task_id>')
def update_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return {"error": "Task not found"}, 404

    schema = TaskSchema()

    try:
        data = schema.load(request.get_json() or {})
    except ValidationError as err:
        return {"errors": err.messages}, 400

    if "category_id" in data:
        category_id = data["category_id"]
        if category_id is not None and db.session.get(Category, category_id) is None:
            return {"errors": {"category_id": ["Category not found."]}}, 400
        task.category_id = category_id

    if "title" in data:
        task.title = data["title"].strip()
    if "description" in data:
        task.description = data["description"]
    if "completed" in data:
        task.completed = data["completed"]
    if "due_date" in data:
        task.due_date = data["due_date"]

    task.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return task.to_dict()


@tasks_bp.delete('/tasks/<int:task_id>')
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return {"error": "Task not found"}, 404

    db.session.delete(task)
    db.session.commit()
    return {"message": "Task deleted"}