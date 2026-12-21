"""WSGI entry point for production servers (Waitress, gunicorn, etc.)."""
from config import Config

Config.validate_production_auth()

from app import app  # noqa: E402  — after production auth guard
