"""Password hashing with Python's standard library only (PBKDF2)."""
import hashlib
import hmac
import secrets

_ITER = 120_000


def hash_password(password):
    salt = secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITER).hex()
    return f"pbkdf2${salt}${dk}"


def check_password(stored, password):
    try:
        _, salt, dk = stored.split("$")
    except ValueError:
        return False
    test = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITER).hex()
    return hmac.compare_digest(test, dk)
