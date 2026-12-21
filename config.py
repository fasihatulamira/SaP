import os
from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default="False"):
    return os.getenv(name, default).lower() in ("true", "1", "t", "y", "yes")


class Config:
    """Application configuration loaded from environment variables."""

    APP_ENV = os.getenv("APP_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")

    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    # Prefer PORT (Render/Railway/Heroku) over FLASK_PORT
    FLASK_PORT = int(os.getenv("PORT") or os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG = _env_bool("FLASK_DEBUG", "False")

    AUTH_ENABLED = _env_bool("AUTH_ENABLED", "True")
    AUTH_USERNAME = os.getenv("AUTH_USERNAME", "admin")
    AUTH_PASSWORD = os.getenv("AUTH_PASSWORD", "")

    AUTH_ADMIN_USERNAME = os.getenv("AUTH_ADMIN_USERNAME") or AUTH_USERNAME
    AUTH_ADMIN_PASSWORD = os.getenv("AUTH_ADMIN_PASSWORD") or AUTH_PASSWORD
    AUTH_USER_USERNAME = os.getenv("AUTH_USER_USERNAME") or os.getenv("AUTH_VIEWER_USERNAME", "")
    AUTH_USER_PASSWORD = os.getenv("AUTH_USER_PASSWORD") or os.getenv("AUTH_VIEWER_PASSWORD", "")

    RATE_LIMIT_ENABLED = _env_bool("RATE_LIMIT_ENABLED", "True")
    RATE_LIMIT_DEFAULT = os.getenv("RATE_LIMIT_DEFAULT", "120 per minute")
    RATE_LIMIT_LOGIN = os.getenv("RATE_LIMIT_LOGIN", "10 per minute")

    SESSION_LIFETIME_MINUTES = int(os.getenv("SESSION_LIFETIME_MINUTES", "30"))

    ROLES = ("admin", "user")

    @classmethod
    def is_production(cls):
        return str(cls.APP_ENV).strip().lower() == "production"

    @classmethod
    def has_auth_passwords(cls):
        return bool(cls.AUTH_ADMIN_PASSWORD or cls.AUTH_USER_PASSWORD)

    @classmethod
    def is_auth_required(cls):
        """Require login when auth is enabled and credentials exist.

        Local development may skip auth when passwords are unset. Production
        fails closed: AUTH_ENABLED without passwords still requires login and
        never grants open admin access.
        """
        if not cls.AUTH_ENABLED:
            return False
        if cls.has_auth_passwords():
            return True
        return cls.is_production()

    @classmethod
    def validate_production_auth(cls):
        """Refuse to boot production when auth is enabled without passwords."""
        if cls.is_production() and cls.AUTH_ENABLED and not cls.has_auth_passwords():
            raise RuntimeError(
                "AUTH_ENABLED is True in production but AUTH_ADMIN_PASSWORD "
                "and AUTH_USER_PASSWORD are empty. Set at least one password "
                "before starting the app."
            )

    @classmethod
    def user_credentials(cls):
        """Return mapping of username -> (password, role)."""
        users = {}
        if cls.AUTH_ADMIN_PASSWORD:
            users[cls.AUTH_ADMIN_USERNAME] = (cls.AUTH_ADMIN_PASSWORD, "admin")
        if cls.AUTH_USER_USERNAME and cls.AUTH_USER_PASSWORD:
            users[cls.AUTH_USER_USERNAME] = (cls.AUTH_USER_PASSWORD, "user")
        return users
