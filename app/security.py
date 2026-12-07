
import secrets
import hmac

from fastapi import Request


def get_csrf_token(request: Request) -> str:
    """Generate a CSRF token and store it in the user's session."""

    # Reuse the existing token during the current session.
    token = request.session.get("csrf_token")

    if not token:
        # Generate a secure, unpredictable token.
        token = secrets.token_urlsafe(32)

        # Store it in the signed session.
        request.session["csrf_token"] = token

    return token


def validate_csrf_token(request: Request, submitted_token: str) -> bool:
    """Compare the submitted token with the session token."""

    session_token = request.session.get("csrf_token")

    if not session_token or not submitted_token:
        return False

    # Constant-time comparison helps prevent timing attacks.
    return hmac.compare_digest(session_token, submitted_token)
