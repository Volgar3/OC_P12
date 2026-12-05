import hashlib
import hmac
from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

_hasher = PasswordHasher()


def hash_password(password):
    """Retourne l'empreinte Argon2id de `password`, à stocker en base."""
    return _hasher.hash(password)


def verify_password(password, password_hash):
    """Retourne True si `password` correspond à l'empreinte `password_hash`."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


@cache
def get_data_key():
    """Retourne la clé de chiffrement des données (DATA_ENCRYPTION_KEY du .env)."""
    from crm.database import get_env

    return get_env("DATA_ENCRYPTION_KEY").encode()


@cache
def get_fernet():
    """Retourne l'outil de chiffrement Fernet construit avec la clé du .env."""
    try:
        return Fernet(get_data_key())
    except ValueError:
        raise RuntimeError(
            "DATA_ENCRYPTION_KEY invalide (voir .env.example pour la générer)."
        ) from None


def encrypt(text):
    return get_fernet().encrypt(text.encode()).decode()


def decrypt(token):
    return get_fernet().decrypt(token.encode()).decode()


def email_index(email):
    index_key = hashlib.sha256(b"email-index:" + get_data_key()).digest()
    return hmac.new(index_key, email.lower().encode(), hashlib.sha256).hexdigest()


class EncryptedText(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else encrypt(value)

    def process_result_value(self, value, dialect):
        return None if value is None else decrypt(value)
