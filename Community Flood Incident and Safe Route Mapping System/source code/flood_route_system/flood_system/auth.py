"""Local prototype PIN authorization using salted PBKDF2-SHA256."""
import hashlib
import hmac
import json
import os
import secrets
from .storage import write_json

MIN_PIN_LENGTH = 4
ITERATIONS = 240_000

def is_configured(path):
    return os.path.isfile(path)

def set_pin(path, pin):
    if len(pin) < MIN_PIN_LENGTH:
        return False
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, ITERATIONS)
    write_json(path, {"salt": salt.hex(), "hash": digest.hex(), "iterations":ITERATIONS})
    return True

def verify_pin(path, pin):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        iterations = int(d["iterations"])
        if not 1 <= iterations <= 2_000_000:
            return False
        digest = hashlib.pbkdf2_hmac("sha256",pin.encode("utf-8"),bytes.fromhex(d["salt"]),iterations)
        return hmac.compare_digest(digest.hex(),d["hash"])
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        return False
