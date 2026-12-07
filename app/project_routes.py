
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.security import get_csrf_token, validate_csrf_token

from app.dependencies import get_db
from app import models

# Create a separate router for all project-related URLs.
router = APIRouter()

# Load HTML templates from the templates directory.
templates = Jinja2Templates(directory="templates")

def get_logged_in_user(request: Request, db: Session):
    """Return the currently logged-in user, or None."""

    # Read the user ID saved during login.
    user_id = request.session.get("user_id")

    if not user_id:
        return None

    # Retrieve the user from the database.
    return db.query(models.User).filter(
        models.User.id == user_id
    ).first()


@router.get("/projects", response_class=HTMLResponse)
def project_list(
    request: Request,
    search: str = "",
    db: Session = Depends(get_db)
):
    # Check whether the user is logged in.
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Start with projects belonging to the current user only.
    query = db.query(models.Project).filter(
        models.Project.owner_id == user.id
    )

    # Apply the search condition only when a search term is provided.
    if search.strip():
        query = query.filter(
            models.Project.name.ilike(f"%{search.strip()}%")
        )

    # Retrieve matching projects, newest first.
    projects = query.order_by(
        models.Project.created_at.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="projects.html",
        context={
            "csrf_token": get_csrf_token(request),
            "user": user,
            "projects": projects,
            "search": search
        }
    )


@router.get("/projects/create", response_class=HTMLResponse)
def create_project_page(request: Request, db: Session = Depends(get_db)):

    # Check authentication before displaying the form.
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="project_form.html",
        context={"csrf_token": get_csrf_token(request), "project": None, "error": None}
    )


@router.post("/projects/create")
def create_project(
    request: Request,
    csrf_token: str = Form(...),
    name: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db)
):
    # Reject requests with a missing or invalid CSRF token.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    # Identify the logged-in user.
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    name = name.strip()

    if not name:
        return templates.TemplateResponse(
            request=request,
            name="project_form.html",
            context={
                "csrf_token": get_csrf_token(request),
                "project": None,
                "error": "Project name is required."
            },
            status_code=400
        )

    # Create a project and associate it with its owner.
    project = models.Project(
        name=name,
        description=description.strip(),
        owner_id=user.id
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return RedirectResponse("/projects", status_code=303)


@router.get("/projects/{project_id}", response_class=HTMLResponse)
def project_details(
    project_id: int,
    request: Request,
    status: str = "",
    db: Session = Depends(get_db)
):
    # Verify that the user is authenticated.
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Check both project ID and ownership to prevent unauthorized access.
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user.id
    ).first()

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    # Start with all tasks belonging to this project.
    task_query = db.query(models.Task).filter(
        models.Task.project_id == project.id
    )

    # Filter tasks by status when a valid status is selected.
    if status in ["Pending", "In Progress", "Completed"]:
        task_query = task_query.filter(
            models.Task.status == status
        )

    # Retrieve the matching tasks.
    tasks = task_query.order_by(
        models.Task.created_at.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="project_details.html",
        context={ 
            "csrf_token": get_csrf_token(request),
            "user": user,
            "project": project,
            "tasks": tasks,
            "selected_status": status
        }
    )


@router.get("/projects/{project_id}/edit", response_class=HTMLResponse)
def edit_project_page(
    project_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Users can edit only their own projects.
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user.id
    ).first()

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    return templates.TemplateResponse(
        request=request,
        name="project_form.html",
        context={"csrf_token": get_csrf_token(request), "project": project, "error": None}
    )


@router.post("/projects/{project_id}/edit")
def update_project(
    project_id: int,
    request: Request,
    csrf_token: str = Form(...),
    name: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db)
):
    # Reject requests with a missing or invalid CSRF token.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user.id
    ).first()

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    name = name.strip()

    if not name:
        return templates.TemplateResponse(
            request=request,
            name="project_form.html",
            context={
                "csrf_token": get_csrf_token(request),
                "project": project,
                "error": "Project name is required."
            },
            status_code=400
        )

    # Update the existing SQLAlchemy model object.
    project.name = name
    project.description = description.strip()

    db.commit()

    return RedirectResponse(
        url=f"/projects/{project.id}",
        status_code=303
    )


@router.post("/projects/{project_id}/delete")
def delete_project(
    project_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db)
):
    # Reject requests with a missing or invalid CSRF token.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = get_logged_in_user(request, db)

    if not user:
        return RedirectResponse("/login", status_code=303)

    # Ensure users cannot delete projects owned by someone else.
    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.owner_id == user.id
    ).first()

    if not project:
        return HTMLResponse("Project not found.", status_code=404)

    # Delete the project. Its related tasks are deleted through
    # the ORM cascade configured in the Project model.
    db.delete(project)
    db.commit()

    return RedirectResponse("/projects", status_code=303)
