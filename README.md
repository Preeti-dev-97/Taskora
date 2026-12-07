# Taskora

**Plan. Organize. Achieve.**

Taskora is a simple project and task management application built with Python and FastAPI. It allows users to organize projects, manage tasks, assign tasks to users, and track their progress.

## Features

- User registration and login
- Secure password hashing
- Session-based authentication
- CSRF protection
- Project CRUD (Create, Read, Update, Delete)
- Task CRUD
- Task assignment to registered users
- Task status and priority management
- Dashboard with project and task statistics
- Project and task ownership protection
- Automated tests

## Technology Stack

- **Backend:** Python 3.12, FastAPI
- **Database:** SQLite
- **ORM:** SQLAlchemy
- **Frontend:** HTML, CSS, Bootstrap, Jinja2
- **Authentication:** Session-based authentication
- **Password Security:** Argon2 password hashing
- **Testing:** Pytest

## Installation

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Taskora
```

### 2. Create a virtual environment

```bash
py -3.12 -m venv .venv
```

### 3. Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
TASKORA_SECRET_KEY=your-secret-key
```

Generate a secure secret key using:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Use the generated value in your `.env` file.

### 6. Start the application

```bash
uvicorn app.main:app --reload
```

Open the application at:

http://127.0.0.1:8000

## Run Tests

Execute the automated test suite:

```bash
pytest -v
```

## Project Structure

```text
Taskora/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── auth.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   ├── models.py
│   ├── validators.py
│   ├── security.py
│   ├── project_routes.py
│   └── task_routes.py
├── templates/
├── static/
│   └── css/
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_projects.py
│   └── test_tasks.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Database

Taskora uses SQLite for data storage. The database file is created automatically when the application starts.

## License

This project is intended for learning and portfolio purposes.
