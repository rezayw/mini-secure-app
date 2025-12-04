import os
import re
import secrets
from datetime import datetime, timedelta
from db import execute

SESSION_TIMEOUT_MINUTES = 60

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
    return bool(re.match(r"^[A-Za-z\s'\-\.]+$", fn.strip()))
