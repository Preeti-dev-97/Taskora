
from app import models
from tests.test_auth import get_csrf_token


def register_and_login(client, email="project@example.com"):
    """Register a test user and log them in."""

    # Register the user.
    csrf_token = get_csrf_token(client, "/register")

    registration_response = client.post(
        "/register",
        data={
            "name": "Project User",
            "email": email,
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert registration_response.status_code == 303

    # Log in using the registered account.
    csrf_token = get_csrf_token(client, "/login")

    login_response = client.post(
        "/login",
        data={
            "email": email,
            "password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert login_response.status_code == 303


def test_user_can_create_project(client, db_session):
    """An authenticated user should be able to create a project."""

    register_and_login(client)

    # Get the CSRF token from the project creation page.
    csrf_token = get_csrf_token(client, "/projects/create")

    response = client.post(
        "/projects/create",
        data={
            "name": "Website Redesign",
            "description": "Redesign the company website.",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303

    # Confirm that the project was saved.
    project = db_session.query(models.Project).filter(
        models.Project.name == "Website Redesign"
    ).first()

    assert project is not None
    assert project.description == "Redesign the company website."


def test_user_cannot_view_another_users_project(client, db_session):
    """A user should not access another user's project."""

    # Register and log in as the first user.
    register_and_login(client, "owner@example.com")

    csrf_token = get_csrf_token(client, "/projects/create")

    # Create a project owned by the first user.
    client.post(
        "/projects/create",
        data={
            "name": "Private Project",
            "description": "This belongs to the first user.",
            "csrf_token": csrf_token
        }
    )

    project = db_session.query(models.Project).filter(
        models.Project.name == "Private Project"
    ).first()

    assert project is not None

    project_id = project.id

    # Log out the first user.
    csrf_token = get_csrf_token(client, "/dashboard")
    client.post("/logout", data={"csrf_token": csrf_token})

    # Register and log in as a second user.
    register_and_login(client, "other@example.com")

    # Try to access the first user's project.
    response = client.get(
        f"/projects/{project_id}",
        follow_redirects=False
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_project(client, db_session):
    """A user should not delete another user's project."""

    # First user creates a project.
    register_and_login(client, "owner2@example.com")

    csrf_token = get_csrf_token(client, "/projects/create")

    client.post(
        "/projects/create",
        data={
            "name": "Protected Project",
            "description": "Only the owner can delete this.",
            "csrf_token": csrf_token
        }
    )

    project = db_session.query(models.Project).filter(
        models.Project.name == "Protected Project"
    ).first()

    assert project is not None
    project_id = project.id

    # Log out the owner.
    csrf_token = get_csrf_token(client, "/dashboard")
    client.post("/logout", data={"csrf_token": csrf_token})

    # Second user logs in.
    register_and_login(client, "other2@example.com")

    csrf_token = get_csrf_token(client, "/dashboard")

    # Attempt to delete the first user's project.
    response = client.post(
        f"/projects/{project_id}/delete",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    assert response.status_code == 404

    # Confirm that the original project still exists.
    project = db_session.query(models.Project).filter(
        models.Project.id == project_id
    ).first()

    assert project is not None


def test_user_can_update_own_project(client, db_session):
    """A project owner should be able to update their project."""

    register_and_login(client, "update@example.com")

    # Create a project.
    csrf_token = get_csrf_token(client, "/projects/create")

    client.post(
        "/projects/create",
        data={
            "name": "Old Project Name",
            "description": "Old description",
            "csrf_token": csrf_token
        }
    )

    project = db_session.query(models.Project).filter(
        models.Project.name == "Old Project Name"
    ).first()

    assert project is not None

    # Load the edit page and obtain its CSRF token.
    edit_url = f"/projects/{project.id}/edit"
    csrf_token = get_csrf_token(client, edit_url)

    # Submit updated project details.
    response = client.post(
        edit_url,
        data={
            "name": "Updated Project Name",
            "description": "Updated description",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303

    # Verify that the database contains the updated values.
    db_session.refresh(project)

    assert project.name == "Updated Project Name"
    assert project.description == "Updated description"


def test_user_can_delete_own_project(client, db_session):
    """A project owner should be able to delete their project."""

    register_and_login(client, "delete@example.com")

    # Create a project.
    csrf_token = get_csrf_token(client, "/projects/create")

    client.post(
        "/projects/create",
        data={
            "name": "Project To Delete",
            "description": "This project will be deleted.",
            "csrf_token": csrf_token
        }
    )

    project = db_session.query(models.Project).filter(
        models.Project.name == "Project To Delete"
    ).first()

    assert project is not None
    project_id = project.id

    # Obtain the CSRF token from the dashboard.
    csrf_token = get_csrf_token(client, "/dashboard")

    # Delete the project.
    response = client.post(
        f"/projects/{project_id}/delete",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    assert response.status_code == 303

    # Confirm that the project no longer exists.
    deleted_project = db_session.query(models.Project).filter(
        models.Project.id == project_id
    ).first()

    assert deleted_project is None
