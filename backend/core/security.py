import hashlib
import secrets
from base64 import urlsafe_b64encode

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from core.config import settings


def _get_fernet_key() -> bytes:
    raw = (settings.SECRET_KEY + "agentic-salt").encode()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"agentic-db-conn-enc",
        iterations=100000,
    )
    key = kdf.derive(raw)
    return urlsafe_b64encode(key)


def encrypt_connection_string(plain: str) -> str:
    f = Fernet(_get_fernet_key())
    return f.encrypt(plain.encode()).decode()


def decrypt_connection_string(encrypted: str) -> str:
    f = Fernet(_get_fernet_key())
    return f.decrypt(encrypted.encode()).decode()


def hash_api_key(plain_key: str) -> str:
    return hashlib.sha256(plain_key.encode()).hexdigest()


def generate_api_key_prefix(plain_key: str) -> str:
    return plain_key[:8] if len(plain_key) >= 8 else plain_key


def generate_api_key_secret() -> str:
    return f"ak_{secrets.token_urlsafe(32)}"
