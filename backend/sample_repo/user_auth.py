"""User authentication utilities."""

import hashlib
import secrets


def hash_password(password: str) -> str:
    """
    Hashes a password using SHA-256 with a random salt.
    WHY: Storing plain passwords is a critical security vulnerability.
    Salting prevents rainbow table attacks.
    """
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifies a password against its stored hash."""
    salt, original_hash = stored_hash.split(":")
    check_hash = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return check_hash == original_hash


def generate_token(length: int = 32) -> str:
    """Generates a secure random token for sessions."""
    return secrets.token_urlsafe(length)