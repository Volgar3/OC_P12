"""Tests unitaires du hachage des mots de passe, du fichier token et du JWT."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest

from crm.controllers.base import JWT_ALGORITHM, Controller
from crm.database import get_env
from crm.exceptions import AuthenticationError
from crm.managers.token import TokenManager
from crm.security import hash_password, verify_password


def test_hash_password_is_salted_and_never_plain():
    first, second = hash_password("Test1234"), hash_password("Test1234")
    assert first != second
    assert "Test1234" not in first
    assert first.startswith("$argon2id$")


def test_verify_password():
    password_hash = hash_password("Test1234")
    assert verify_password("Test1234", password_hash)
    assert not verify_password("mauvais", password_hash)
    assert not verify_password("Test1234", "pas-une-empreinte")


def test_token_manager_save_load_delete(token_file):
    tokens = TokenManager()
    assert tokens.load() is None
    tokens.save("abc")
    assert tokens.load() == "abc"
    assert token_file.stat().st_mode & 0o777 == 0o600
    tokens.delete()
    assert tokens.load() is None
    tokens.delete()  # supprimer un token absent ne plante pas


def test_create_token_contains_id_group_and_expiry():
    user = SimpleNamespace(id=42, group=SimpleNamespace(name="gestion"))
    token = Controller(session=None).create_token(user)
    payload = jwt.decode(token, get_env("JWT_SECRET"), algorithms=[JWT_ALGORITHM])
    assert payload["sub"] == "42"
    assert payload["group"] == "gestion"
    lifetime = payload["exp"] - datetime.now(timezone.utc).timestamp()
    assert 3500 < lifetime <= 3600


def write_token(payload, secret=None):
    TokenManager().save(
        jwt.encode(payload, secret or get_env("JWT_SECRET"), algorithm=JWT_ALGORITHM)
    )


@pytest.mark.parametrize(
    ("setup", "message"),
    [
        (lambda: None, "pas connecté"),
        (
            lambda: write_token(
                {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)}
            ),
            "session expirée",
        ),
        (lambda: TokenManager().save("pas-un-jwt"), "session invalide"),
        (
            lambda: write_token(
                {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                secret="un-autre-secret-de-plus-de-trente-deux-caracteres",
            ),
            "session invalide",
        ),
    ],
    ids=["absent", "expiré", "illisible", "signé avec une autre clé"],
)
def test_get_current_user_refuses_bad_tokens(setup, message):
    setup()
    with pytest.raises(AuthenticationError, match=message):
        Controller(session=None).get_current_user()
