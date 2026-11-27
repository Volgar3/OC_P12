"""Tests d'intégration : création, modification et suppression des collaborateurs."""

from crm.controllers.user import UserController
from crm.managers.user import UserManager
from crm.security import verify_password
from tests.conftest import PASSWORD


def test_create_user(session, users, keyboard, login_as, sentry_events):
    login_as(users["gestion"])
    # nom vide refusé, email invalide puis déjà pris refusés, mots de passe
    # trop court puis différents refusés
    keyboard(
        "",
        "Jean Test",
        "bad",
        "gestion@pytest.local",
        "jean@pytest.local",
        "3",
        "court",
        "Secret123",
        "Autre123",
        "Secret123",
        "Secret123",
    )
    user = UserController(session).create_user()
    assert user.name == "Jean Test" and user.group.name == "support"
    assert verify_password("Secret123", user.password_hash)
    assert sentry_events == [
        (
            "Collaborateur créé",
            {
                "user_id": user.id,
                "department": "support",
                "author_id": users["gestion"].id,
            },
        )
    ]


def test_create_user_requires_permission(session, users, login_as, capsys):
    login_as(users["commercial1"])
    assert UserController(session).create_user() is None
    assert "pas les droits de créer un utilisateur" in capsys.readouterr().out


def test_first_account_can_be_created_without_login(
    session, groups, keyboard, monkeypatch, sentry_events
):
    monkeypatch.setattr(UserManager, "has_any", lambda self: False)
    keyboard("Premier Admin", "admin@pytest.local", "2", PASSWORD, PASSWORD)
    user = UserController(session).create_user()
    assert user.group.name == "gestion"
    assert sentry_events[0][1]["author_id"] is None


def test_update_user_keeps_values_on_enter_and_changes_password(
    session, users, keyboard, login_as, sentry_events
):
    login_as(users["gestion"])
    keyboard(
        "support2@pytest.local",
        "Support Renommé",
        "",
        "",
        "Y",
        "Nouveau123",
        "Nouveau123",
    )
    user = UserController(session).update_user()
    assert user.name == "Support Renommé"
    assert user.email == "support2@pytest.local"
    assert user.group.name == "support"
    assert verify_password("Nouveau123", user.password_hash)
    assert sentry_events[0][0] == "Collaborateur modifié"


def test_update_user_unknown_email(session, users, keyboard, login_as, capsys):
    login_as(users["gestion"])
    keyboard("personne@pytest.local")
    assert UserController(session).update_user() is None
    assert "aucun collaborateur" in capsys.readouterr().out


def test_delete_user_refuses_own_account(session, users, keyboard, login_as, capsys):
    login_as(users["gestion"])
    keyboard("gestion@pytest.local")
    assert UserController(session).delete_user() is None
    assert "votre propre compte" in capsys.readouterr().out


def test_delete_user_refuses_commercial_with_clients(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["gestion"])
    keyboard("commercial1@pytest.local")
    assert UserController(session).delete_user() is None
    assert "possède 1 client(s)" in capsys.readouterr().out


def test_delete_user_cancelled(session, users, keyboard, login_as):
    login_as(users["gestion"])
    keyboard("support2@pytest.local", "N")
    assert UserController(session).delete_user() is None
    assert UserManager(session).get_by_email("support2@pytest.local")


def test_delete_support_frees_its_events(
    session, users, data, keyboard, login_as, capsys, sentry_events
):
    login_as(users["gestion"])
    keyboard("support1@pytest.local", "Y")
    assert UserController(session).delete_user() == "Support Un"
    assert UserManager(session).get_by_email("support1@pytest.local") is None
    assert data["supported"].support_contact is None
    assert "support de 1 événement(s)" in capsys.readouterr().out
    assert sentry_events[0][0] == "Collaborateur supprimé"
