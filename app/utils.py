from functools import wraps

from flask import jsonify
from flask_login import current_user

from .models import UserRole


def require_roles(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({"error": "authentication required"}), 401
            if current_user.role not in roles:
                return jsonify({"error": "forbidden"}), 403
            return func(*args, **kwargs)
        return wrapper
    return decorator


def ensure_cashier():
    return require_roles(UserRole.CASHIER, UserRole.SUPERVISOR, UserRole.ADMIN)
