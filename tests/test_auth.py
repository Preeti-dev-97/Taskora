from html.parser import HTMLParser
from app import models
from app.auth import verify_password


class CSRFTokenParser(HTMLParser):
    """Extract the CSRF token from an HTML form."""

    def __init__(self):
        super().__init__()
        self.token = None

    def handle_starttag(self, tag, attrs):
        # Convert HTML attributes into a dictionary.
        attributes = dict(attrs)

        # Find the hidden input containing the CSRF token.
        if tag == "input" and attributes.get("name") == "csrf_token":
            self.token = attributes.get("value")


def get_csrf_token(client, url):
    """Load a page and return its CSRF token."""

    response = client.get(url)
    assert response.status_code == 200

    parser = CSRFTokenParser()
    parser.feed(response.text)

    assert parser.token is not None

    return parser.token


def test_register_page_loads(client):
    """The registration page should be accessible."""
    response = client.get("/register")

    assert response.status_code == 200
    assert "register" in response.text.lower()


def test_login_page_loads(client):
    """The login page should be accessible."""
    response = client.get("/login")

    assert response.status_code == 200
    assert "login" in response.text.lower()


def test_dashboard_requires_login(client):
    """Unauthenticated users should not access the dashboard."""
    response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code in [302, 303]
    assert response.headers["location"] == "/login"


def test_user_can_register(client):
    """A user should be able to register with valid details."""

    # First, load the registration page to obtain its CSRF token.
    page = client.get("/register")
    csrf_token = client.cookies.get("session")

    # Submit valid registration details.
    response = client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "test@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code in [302, 303]


def test_user_can_register(client):
    """A user should be able to register with valid details."""

    csrf_token = get_csrf_token(client, "/register")

    response = client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "test@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code in [302, 303]
    assert response.headers["location"] == "/login"


def test_duplicate_email_registration(client):
    """Registration should reject an email that already exists."""

    # Register the user for the first time.
    csrf_token = get_csrf_token(client, "/register")

    first_response = client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "duplicate@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert first_response.status_code in [302, 303]

    # Load a fresh form to obtain a valid CSRF token.
    csrf_token = get_csrf_token(client, "/register")

    # Try registering again with the same email.
    second_response = client.post(
        "/register",
        data={
            "name": "Another User",
            "email": "duplicate@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert second_response.status_code == 200
    assert "already registered" in second_response.text.lower()



def test_user_can_login(client, db_session):
    """A registered user should be able to log in."""

    # Step 1: Get a CSRF token from the registration page.
    csrf_token = get_csrf_token(client, "/register")

    # Step 2: Register the user exactly once.
    registration_response = client.post(
        "/register",
        data={
            "name": "Login User",
            "email": "login@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert registration_response.status_code == 303

    # Step 3: Verify that the user was saved in the test database.
    registered_user = db_session.query(models.User).filter(
        models.User.email == "login@example.com"
    ).first()

    assert registered_user is not None

    # Verify that the stored password hash matches the original password.
    assert verify_password("password123", registered_user.password)

    # Step 4: Get a CSRF token from the login page.
    csrf_token = get_csrf_token(client, "/login")

    # Step 5: Submit valid login credentials.
    response = client.post(
        "/login",
        data={
            "email": "login@example.com",
            "password": "password123",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    # Step 6: Verify that the authenticated user can access the dashboard.
    dashboard_response = client.get("/dashboard")

    assert dashboard_response.status_code == 200



def test_login_with_wrong_password(client):
    """Login should fail when the password is incorrect."""

    # Register a user.
    csrf_token = get_csrf_token(client, "/register")

    client.post(
        "/register",
        data={
            "name": "Login User",
            "email": "wrongpass@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        }
    )

    # Try logging in with an incorrect password.
    csrf_token = get_csrf_token(client, "/login")

    response = client.post(
        "/login",
        data={
            "email": "wrongpass@example.com",
            "password": "wrongpassword",
            "csrf_token": csrf_token
        },
        follow_redirects=False
    )

    assert response.status_code == 401
    assert "invalid" in response.text.lower()


def test_user_can_logout(client):
    """After logout, the user should no longer access protected pages."""

    # Register a user.
    csrf_token = get_csrf_token(client, "/register")

    client.post(
        "/register",
        data={
            "name": "Logout User",
            "email": "logout@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "csrf_token": csrf_token
        }
    )

    # Log in.
    csrf_token = get_csrf_token(client, "/login")

    client.post(
        "/login",
        data={
            "email": "logout@example.com",
            "password": "password123",
            "csrf_token": csrf_token
        }
    )

    # Confirm that the user is logged in.
    dashboard_response = client.get("/dashboard")
    assert dashboard_response.status_code == 200

    # Get a CSRF token for the logout form.
    csrf_token = get_csrf_token(client, "/dashboard")

    # Log out.
    logout_response = client.post(
        "/logout",
        data={"csrf_token": csrf_token},
        follow_redirects=False
    )

    assert logout_response.status_code == 303
    assert logout_response.headers["location"] == "/login"

    # A logged-out user should no longer access the dashboard.
    response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code in [302, 303]
    assert response.headers["location"] == "/login"
