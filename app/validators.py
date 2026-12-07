
import re


def validate_email(email: str) -> bool:
    """Check whether an email address has a basic valid format."""

    # Match a simple email structure: name@domain.extension
    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"

    return re.match(pattern, email) is not None


def validate_password(password: str) -> bool:
    """Require a password with at least 8 characters."""

    return len(password) >= 8


def validate_name(name: str) -> bool:
    """Ensure the name is not empty and is not excessively long."""

    return 0 < len(name.strip()) <= 100
