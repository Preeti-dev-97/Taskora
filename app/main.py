
from fastapi import FastAPI, Request, Depends, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
# Import project management routes.
from app.project_routes import router as project_router
from app.task_routes import router as task_router
from app.config import SECRET_KEY
from app.security import get_csrf_token, validate_csrf_token

from app.database import engine, Base
from app import models
from app.dependencies import get_db
from app.auth import hash_password, verify_password
from app.validators import validate_email, validate_password, validate_name

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Taskora",
    description="Plan. Organize. Achieve.",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Include all project management endpoints.
app.include_router(project_router)
app.include_router(task_router)


app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=False
)

templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={}
    )

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"csrf_token": get_csrf_token(request), "error": None}
    )

@app.post("/register", response_class=HTMLResponse)
def register_user(
    request: Request,
    csrf_token: str = Form(...),
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Reject requests without a valid CSRF token.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    email = email.strip().lower()
    name = name.strip()

    # Validate the user's name.
    if not validate_name(name):
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Name is required and must be under 100 characters."},
            status_code=400
        )

    # Validate the email format.
    if not validate_email(email):
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Please enter a valid email address."},
            status_code=400
        )

    # Validate the password length.
    if not validate_password(password):
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"csrf_token": get_csrf_token(request), "error": "Password must contain at least 8 characters."},
            status_code=400
        )

    if not name or not email:
        error = "Name and email are required."

    elif len(password) < 8:
        error = "Password must contain at least 8 characters."

    elif password != confirm_password:
        error = "Passwords do not match."

    elif db.query(models.User).filter(
        models.User.email == email
    ).first():
        error = "This email is already registered."

    else:
        user = models.User(
            name=name,
            email=email,
            password=hash_password(password)
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return RedirectResponse(
            url="/login",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"error": error}
    )

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"csrf_token": get_csrf_token(request), "error": None}
    )


@app.post("/login", response_class=HTMLResponse)
def login_user(
    request: Request,
    csrf_token: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Reject requests without a valid CSRF token.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)
    user = db.query(models.User).filter(
        models.User.email == email.strip().lower()
    ).first()

    if not user or not verify_password(password, user.password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"csrf_token": get_csrf_token(request), "error": "Invalid email or password."},
            status_code=401
        )

    request.session["user_id"] = user.id

    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )


@app.post("/logout")
def logout(
    request: Request,
    csrf_token: str = Form(...)
):
    # Verify the token before changing the session.
    if not validate_csrf_token(request, csrf_token):
        return HTMLResponse("Invalid CSRF token.", status_code=403)

    request.session.clear()

    return RedirectResponse("/login", status_code=303)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):

    # Get the logged-in user's ID from the session.
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/login", status_code=303)

    # Retrieve the logged-in user.
    user = db.query(models.User).filter(
        models.User.id == user_id
    ).first()

    if not user:
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    # Get all projects owned by this user.
    projects = db.query(models.Project).filter(
        models.Project.owner_id == user.id
    ).all()

    # Count all tasks belonging to the user's projects.
    total_tasks = db.query(models.Task).join(
        models.Project
    ).filter(
        models.Project.owner_id == user.id
    ).count()

    # Count tasks according to their status.
    pending_tasks = db.query(models.Task).join(
        models.Project
    ).filter(
        models.Project.owner_id == user.id,
        models.Task.status == "Pending"
    ).count()

    in_progress_tasks = db.query(models.Task).join(
        models.Project
    ).filter(
        models.Project.owner_id == user.id,
        models.Task.status == "In Progress"
    ).count()

    completed_tasks = db.query(models.Task).join(
        models.Project
    ).filter(
        models.Project.owner_id == user.id,
        models.Task.status == "Completed"
    ).count()

    # Show the latest five tasks across the user's projects.
    recent_tasks = db.query(models.Task).join(
        models.Project
    ).filter(
        models.Project.owner_id == user.id
    ).order_by(
        models.Task.created_at.desc()
    ).limit(5).all()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": user,
            "csrf_token": get_csrf_token(request),
            "projects": projects,
            "total_projects": len(projects),
            "total_tasks": total_tasks,
            "pending_tasks": pending_tasks,
            "in_progress_tasks": in_progress_tasks,
            "completed_tasks": completed_tasks,
            "recent_tasks": recent_tasks
        }
    )
