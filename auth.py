import os
import re
import secrets
from datetime import datetime, timedelta
from db import execute

SESSION_TIMEOUT_MINUTES = 60
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

def _get_ph():
    # Lazy import to avoid requiring argon2 when running light tests
    from argon2 import PasswordHasher
    return PasswordHasher()

def hash_password(password: str) -> str:
    ph = _get_ph()
    return ph.hash(password)

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        ph = _get_ph()
        return ph.verify(stored_hash, password)
    except Exception:
        return False

def create_user(username: str, password: str, full_name: str = '') -> bool:
    password_hash = hash_password(password)
    try:
        execute(
            "INSERT INTO users (username, password_hash, full_name) VALUES (?, ?, ?)",
            (username, password_hash, full_name.strip()),
            commit=True,
        )
        return True
    except Exception:
        return False

def get_user_by_username(username: str):
    return execute("SELECT * FROM users WHERE username = ?", (username,), fetchone=True)

def get_user_by_id(user_id: int):
    return execute("SELECT * FROM users WHERE id = ?", (user_id,), fetchone=True)

def generate_session_token() -> str:
    return secrets.token_urlsafe(32)

def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)

def valid_username(u: str) -> bool:
    return bool(re.match(r'^[A-Za-z0-9_\-]{3,30}$', u))

def valid_password(p: str) -> bool:
    """
    Validate password strength:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character (@, #, $, %, ^, &, *, !, -)
    """
    if len(p) < 8:
        return False
    if not re.search(r'[A-Z]', p):
        return False
    if not re.search(r'[a-z]', p):
        return False
    if not re.search(r'\d', p):
        return False
    if not re.search(r'[@#$%^&*!\-]', p):
        return False
    return True

def check_password_strength(p: str) -> dict:
    """
    Return detailed password strength feedback.
    Returns dict with 'score' (0-5) and 'messages' list.
    """
    messages = []
    score = 0
    
    if len(p) >= 8:
        score += 1
    else:
        messages.append('Minimal 8 karakter')
    
    if re.search(r'[A-Z]', p):
        score += 1
    else:
        messages.append('Minimal 1 huruf besar (A-Z)')
    
    if re.search(r'[a-z]', p):
        score += 1
    else:
        messages.append('Minimal 1 huruf kecil (a-z)')
    
    if re.search(r'\d', p):
        score += 1
    else:
        messages.append('Minimal 1 angka (0-9)')
    
    if re.search(r'[@#$%^&*!\-]', p):
        score += 1
    else:
        messages.append('Minimal 1 karakter spesial (@#$%^&*!-)')
    
    return {'score': score, 'messages': messages}

def valid_fullname(fn: str) -> bool:
    """
    Validate full name: 3-100 chars, letters, spaces, and common punctuation allowed.
    """
    if not fn or len(fn.strip()) < 3 or len(fn.strip()) > 100:
        return False
    return bool(re.match(r'^[A-Za-z\s.\-]+$', fn.strip()))

def validate_csrf_token(submitted_token: str, session_token: str) -> bool:
    """Validate CSRF token using constant-time comparison"""
    if not submitted_token or not session_token:
        return False
    return secrets.compare_digest(submitted_token, session_token)

def record_login_attempt(username: str, success: bool) -> None:
    """Record login attempt for rate limiting"""
    try:
        execute(
            "INSERT INTO login_attempts (username, success, attempted_at) VALUES (?, ?, ?)",
            (username, 1 if success else 0, datetime.utcnow().isoformat()),
            commit=True
        )
    except Exception:
        pass

def is_account_locked(username: str) -> bool:
    """Check if account is locked due to too many failed attempts"""
    try:
        cutoff = (datetime.utcnow() - timedelta(minutes=LOCKOUT_DURATION_MINUTES)).isoformat()
        result = execute(
            "SELECT COUNT(*) as count FROM login_attempts WHERE username = ? AND success = 0 AND attempted_at > ?",
            (username, cutoff),
            fetchone=True
        )
        if result and result['count'] >= MAX_LOGIN_ATTEMPTS:
            return True
        return False
    except Exception:
        return False

def get_remaining_lockout_time(username: str) -> int:
    """Get remaining lockout time in minutes"""
    try:
        cutoff = (datetime.utcnow() - timedelta(minutes=LOCKOUT_DURATION_MINUTES)).isoformat()
        result = execute(
            "SELECT attempted_at FROM login_attempts WHERE username = ? AND success = 0 AND attempted_at > ? ORDER BY attempted_at ASC LIMIT 1",
            (username, cutoff),
            fetchone=True
        )
        if result:
            first_attempt = datetime.fromisoformat(result['attempted_at'])
            unlock_time = first_attempt + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
            remaining = (unlock_time - datetime.utcnow()).total_seconds() / 60
            return max(0, int(remaining))
        return 0
    except Exception:
        return 0

def sanitize_html(text: str) -> str:
    """Sanitize HTML to prevent XSS attacks"""
    import bleach
    allowed_tags = ['b', 'i', 'u', 'em', 'strong', 'p', 'br']
    allowed_attrs = {}
    return bleach.clean(text, tags=allowed_tags, attributes=allowed_attrs, strip=True)
    return bool(re.match(r"^[A-Za-z\s'\-\.]+$", fn.strip()))
