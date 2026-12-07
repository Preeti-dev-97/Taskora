
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.security import get_csrf_token, validate_csrf_token

from app.dependencies import get_db
from app import models


# Keep all task-related routes in a separate router.
router = APIRouter()

# Load templates from the templates folder.
templates = Jinja2Templates(directory="templates")

# Only these status and priority values are allowed.
VALID_STATUSES = ["Pending", "In Progress", "Completed"]
VALID_PRIORITIES = ["Low", "Medium", "High"]


def get_logged_in_user(request: Request, db: Session):
    """Find the currently logged-in user."""

    user_id = request.session.get("user_id")

    if not user_id:
        return None

    return db.query(models.User).filter(
        models.User.id == user_id
    ).first()


def get_owned_project(project_id: int, user, db: Session):
    """Return a project only if it belongs to the logged-in user."""

    return db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user.id
    ).first()


def get_owned_task(task_id: int, user, db: Session):
    """Return a task only if its project belongs to the logged-in user."""

    return db.query(models.Task).join(
        models.Project
    ).filter(
        models.Task.id == task_id,
        models.Project.owner_id == user.id
    ).first()


def render_task_form(
    request,
    project,
    users,
    task=None,
    error=None,
    form_data=None,
    status_code=200
):
    """Render the shared create/edit task form."""

    return templates.TemplateResponse(
        request=request,
        name="task_form.html",
        context={
            "csrf_token": get_csrf_token(request),
            "project": project,
            "users": users,
            "task": task,
            "error": error,
            "form_data": form_data or {}
        },
        status_code=status_code
    )


def validate_task_data(title, assigned_to, task_status, priority, db):
    """Validate task fields and return the selected assignee ID."""

    if not title.strip():
        return None, "Task title is required."

    if task_status not in VALID_STATUSES:
        return None, "Invalid task status."

    if priority not in VALID_PRIORITIES:
        return None, "Invalid task priority."

    # Assignment is optional. If supplied, the user must exist.
    if assigned_to.strip():
        try:
            assigned_user_id = int(assigned_to)
        except ValueError:
            return None, "Invalid assignee."

        assigned_user = db.query(models.User).filter(
            models.User.id == assigned_user_id
        ).first()

        if not assigned_user:
            return None, "Selected user does not exist."

        return assigned_user_id, None

    return None, None


@router.get("/projects/{project_id}/tasks/create")
def create_task_page(
    project_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Make sure the project belongs to the current user.
    project = get_owned_project(project_id, user, db)

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    # Users available for task assignment.
    users = db.query(models.User).order_by(models.User.name).all()

    return render_task_form(request, project, users)


@router.post("/projects/{project_id}/tasks/create")
def create_task(
    project_id: int,
    request: Request,
    csrf_token: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    assigned_to: str = Form(""),
    task_status: str = Form("Pending"),
    priority: str = Form("Medium"),
    db: Session = Depends(get_db)
):
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    project = get_owned_project(project_id, user, db)

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    users = db.query(models.User).order_by(models.User.name).all()

    # Validate form data before saving it.
    assigned_user_id, error = validate_task_data(
        title, assigned_to, task_status, priority, db
    )

    form_data = {
        "title": title,
        "description": description,
        "assigned_to": assigned_to,
        "status": task_status,
        "priority": priority
    }

    if error:
        return render_task_form(
            request, project, users,
            error=error,
            form_data=form_data,
            status_code=400
        )

    # Create the task and connect it to its project.
    task = models.Task(
        title=title.strip(),
        description=description.strip(),
        project_id=project.id,
        assigned_to=assigned_user_id,
        status=task_status,
        priority=priority
    )

    db.add(task)
    db.commit()

    return RedirectResponse(
        url=f"/projects/{project.id}",
        status_code=303
    )


@router.get("/tasks/{task_id}/edit")
def edit_task_page(
    task_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Prevent editing tasks in another user's projects.
    task = get_owned_task(task_id, user, db)

    if not task:
        return HTMLResponse("Task not found.", status_code=404)

    users = db.query(models.User).order_by(models.User.name).all()

    return render_task_form(
        request, task.project, users, task=task
    )


@router.post("/tasks/{task_id}/edit")
def update_task(
    task_id: int,
    request: Request,
    csrf_token: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    assigned_to: str = Form(""),
    task_status: str = Form("Pending"),
    priority: str = Form("Medium"),
    db: Session = Depends(get_db)
):
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    task = get_owned_task(task_id, user, db)

    if not task:
        return HTMLResponse("Task not found.", status_code=404)

    users = db.query(models.User).order_by(models.User.name).all()

    assigned_user_id, error = validate_task_data(
        title, assigned_to, task_status, priority, db
    )

    form_data = {
        "title": title,
        "description": description,
        "assigned_to": assigned_to,
        "status": task_status,
        "priority": priority
    }

    if error:
        return render_task_form(
            request, task.project, users,
            task=task,
            error=error,
            form_data=form_data,
            status_code=400
        )

    # Update the existing task instead of creating another one.
    task.title = title.strip()
    task.description = description.strip()
    task.assigned_to = assigned_user_id
    task.status = task_status
    task.priority = priority

    db.commit()

    return RedirectResponse(
        url=f"/projects/{task.project_id}",
        status_code=303
    )


@router.post("/tasks/{task_id}/delete")
def delete_task(
    task_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db)
):
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    task = get_owned_task(task_id, user, db)

    if not task:
        return HTMLResponse("Task not found.", status_code=404)

    project_id = task.project_id

    db.delete(task)
    db.commit()

    return RedirectResponse(
        url=f"/projects/{project_id}",
        status_code=303
    )
