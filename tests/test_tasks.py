from tests.test_auth import get_csrf_token
from tests.test_projects import register_and_login
from app import models


def create_test_project(client, db_session):
    """Create a project for task-related tests."""

    register_and_login(client)

    csrf_token = get_csrf_token(client, "/projects/create")

    client.post(
        "/projects/create",
        data={
            "name": "Task Test Project",
            "description": "Project created for task testing.",
            "csrf_token": csrf_token
        }
    )

    project = db_session.query(models.Project).filter(
        models.Project.name == "Task Test Project"
    ).first()

    assert project is not None

    return project


def test_user_can_create_task(client, db_session):
    """An authenticated user should be able to create a task."""

    project = create_test_project(client, db_session)

    # Load the task creation page and obtain its CSRF token.
    task_url = f"/projects/{project.id}/tasks/create"
    csrf_token = get_csrf_token(client, task_url)

    # Submit task details.
    response = client.post(
        task_url,
        data={
            "title": "Build Login Page",
            "description": "Create the login page for Taskora.",
            "assigned_to": "",
            "status": "Pending",
            "priority": "High",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303

    # Confirm the task was saved.
    task = db_session.query(models.Task).filter(
        models.Task.title == "Build Login Page"
    ).first()

    assert task is not None
    assert task.project_id == project.id
    assert task.status == "Pending"
    assert task.priority == "High"


def test_user_can_assign_task_to_another_user(client, db_session):
    """A task should be assignable to another registered user."""

    # Register and log in as the project owner.
    project = create_test_project(client, db_session)

    # Register a second user who will receive the task.
    csrf_token = get_csrf_token(client, "/register")

    registration_response = client.post(
        "/register",
        data={
            "name": "Task Assignee",
            "email": "assignee@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert registration_response.status_code == 303

    # Retrieve the second user's database ID.
    assignee = db_session.query(models.User).filter(
        models.User.email == "assignee@example.com"
    ).first()

    assert assignee is not None

    # Create a task and assign it to the second user.
    task_url = f"/projects/{project.id}/tasks/create"
    csrf_token = get_csrf_token(client, task_url)

    response = client.post(
        task_url,
        data={
            "title": "Prepare Documentation",
            "description": "Write project documentation.",
            "assigned_to": str(assignee.id),
            "status": "Pending",
            "priority": "Medium",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303

    # Verify the assignment in the database.
    task = db_session.query(models.Task).filter(
        models.Task.title == "Prepare Documentation"
    ).first()

    assert task is not None
    assert task.assigned_to == assignee.id


def test_user_can_update_task(client, db_session):
    """A project owner should be able to update their task."""

    project = create_test_project(client, db_session)

    # Create a task first.
    csrf_token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Old Task Title",
            "description": "Old description",
            "assigned_to": "",
            "status": "Pending",
            "priority": "Low",
            "csrf_token": csrf_token
        }
    )

    task = db_session.query(models.Task).filter(
        models.Task.title == "Old Task Title"
    ).first()

    assert task is not None

    # Load the task edit page and obtain its CSRF token.
    edit_url = f"/tasks/{task.id}/edit"
    csrf_token = get_csrf_token(client, edit_url)

    # Submit updated task information.
    response = client.post(
        edit_url,
        data={
            "title": "Updated Task Title",
            "description": "Updated description",
            "assigned_to": "",
            "task_status": "In Progress",
            "priority": "High",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303

    # Refresh the database object to retrieve updated values.
    db_session.refresh(task)

    assert task.title == "Updated Task Title"
    assert task.description == "Updated description"
    assert task.status == "In Progress"
    assert task.priority == "High"


def test_user_can_delete_task(client, db_session):
    """A project owner should be able to delete their task."""

    project = create_test_project(client, db_session)

    # Create a task.
    csrf_token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Task To Delete",
            "description": "This task will be deleted.",
            "assigned_to": "",
            "task_status": "Pending",
            "priority": "Medium",
            "csrf_token": csrf_token
        }
    )

    task = db_session.query(models.Task).filter(
        models.Task.title == "Task To Delete"
    ).first()

    assert task is not None
    task_id = task.id

    # Obtain a CSRF token.
    csrf_token = get_csrf_token(client, "/dashboard")

    # Delete the task.
    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    assert response.status_code == 303

    # Confirm that the task no longer exists.
    deleted_task = db_session.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    assert deleted_task is None


def test_user_cannot_edit_another_users_task(client, db_session):
    """A user should not edit a task belonging to another user."""

    # First user creates a project and task.
    project = create_test_project(client, db_session)

    csrf_token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Owner Private Task",
            "description": "Only the owner can edit this.",
            "assigned_to": "",
            "task_status": "Pending",
            "priority": "Medium",
            "csrf_token": csrf_token
        }
    )

    task = db_session.query(models.Task).filter(
        models.Task.title == "Owner Private Task"
    ).first()

    assert task is not None
    task_id = task.id

    # Log out the first user.
    csrf_token = get_csrf_token(client, "/dashboard")
    client.post("/logout", data={"csrf_token": csrf_token})

    # Second user logs in.
    register_and_login(client, "taskother@example.com")

    # Attempt to edit the first user's task.
    response = client.get(
        f"/tasks/{task_id}/edit",
        follow_redirects=False
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_task(client, db_session):
    """A user should not delete a task belonging to another user."""

    # First user creates a project and task.
    project = create_test_project(client, db_session)

    csrf_token = get_csrf_token(
        client,
        f"/projects/{project.id}/tasks/create"
    )

    client.post(
        f"/projects/{project.id}/tasks/create",
        data={
            "title": "Protected Task",
            "description": "Only the owner can delete this.",
            "assigned_to": "",
            "task_status": "Pending",
            "priority": "Medium",
            "csrf_token": csrf_token
        }
    )

    task = db_session.query(models.Task).filter(
        models.Task.title == "Protected Task"
    ).first()

    assert task is not None
    task_id = task.id

    # Log out the owner.
    csrf_token = get_csrf_token(client, "/dashboard")
    client.post("/logout", data={"csrf_token": csrf_token})

    # Second user logs in.
    register_and_login(client, "taskother2@example.com")

    # Obtain a valid CSRF token.
    csrf_token = get_csrf_token(client, "/dashboard")

    # Attempt to delete the first user's task.
    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    assert response.status_code == 404

    # Verify that the original task still exists.
    task = db_session.query(models.Task).filter(
        models.Task.id == task_id
    ).first()

    assert task is not None
