"""
Authentication and authorization module for the certificate manager.
"""
from functools import wraps
from flask import session, redirect, url_for, request, abort
import hashlib
import secrets
import string
import time
from datetime import datetime, timedelta


class AuthService:
    def __init__(self, config):
        self.config = config
        self.session_timeout = config.getint('app', 'session_timeout', fallback=3600)
    
    def hash_password(self, password):
        """Hash a password with salt"""
        salt = secrets.token_hex(16)
        return hashlib.sha256((password + salt).encode()).hexdigest() + ':' + salt
    
    def verify_password(self, password, hashed):
        """Verify a password against its hash"""
        try:
            password_hash, salt = hashed.split(':')
            return hashlib.sha256((password + salt).encode()).hexdigest() == password_hash
        except ValueError:
            return False
    
    def is_session_valid(self):
        """Check if the current session is valid"""
        if 'admin' not in session:
            return False
        last_activity = session.get('last_activity')
        if last_activity:
            if time.time() - last_activity > self.session_timeout:
                session.clear()
                return False
        session['last_activity'] = time.time()
        return True

    def login_admin(self, username):
        """Log in an admin user"""
        session['admin'] = username
        session['last_activity'] = time.time()
    
    def logout_admin(self):
        """Log out the current admin"""
        session.clear()


def require_admin(auth_service):
    """Decorator to require admin authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not auth_service.is_session_valid():
                return redirect(url_for('admin_login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def sanitize_input(value, max_length=None, allowed_chars=None):
    """Sanitize user input"""
    if not isinstance(value, str):
        return ""
    
    # Strip whitespace
    value = value.strip()
    
    # Limit length
    if max_length:
        value = value[:max_length]
    
    # Filter allowed characters
    if allowed_chars:
        value = ''.join(c for c in value if c in allowed_chars)
    
    return value


def generate_secure_id(length=32):
    """Generate a cryptographically secure random ID"""
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))


def generate_secure_token(length=64):
    """Generate a cryptographically secure random token"""
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))


def generate_secure_password(length=12):
    """Generate a secure password with mixed characters"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(secrets.choice(chars) for _ in range(length))
    
    # Ensure at least one of each type
    if not any(c.islower() for c in password):
        password = password[:-1] + secrets.choice(string.ascii_lowercase)
    if not any(c.isupper() for c in password):
        password = password[:-1] + secrets.choice(string.ascii_uppercase)
    if not any(c.isdigit() for c in password):
        password = password[:-1] + secrets.choice(string.digits)
    
    return password