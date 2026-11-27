"""Tests d'intégration : connexion, déconnexion et contrôle des permissions."""

from crm.controllers.client import ClientController
from crm.controllers.user import UserController
from tests.conftest import PASSWORD


def test_login_creates_token(session, users, keyboard, token_file, capsys):
    keyboard("gestion@pytest.local", PASSWORD)
    token = UserController(session).login()
    assert token and token_file.read_text() == token
    assert "Bienvenue Gestion Test" in capsys.readouterr().out


def test_login_retries_then_succeeds(session, users, keyboard, capsys):
    keyboard(
        "gestion@pytest.local",
        "mauvais",
        "inconnu@pytest.local",
        PASSWORD,
        "gestion@pytest.local",
        PASSWORD,
    )
    assert UserController(session).login()
    out = capsys.readouterr().out
    assert "2 essai(s) restant(s)" in out and "1 essai(s) restant(s)" in out


def test_login_stops_after_three_failures(session, users, keyboard, token_file, capsys):
    keyboard(*["gestion@pytest.local", "mauvais"] * 3)
    assert UserController(session).login() is None
    assert not token_file.exists()
    assert "0 essai(s) restant(s)" in capsys.readouterr().out


def test_login_when_already_logged_in_keeps_session(
    session, users, keyboard, login_as, token_file, capsys
):
    login_as(users["gestion"])
    before = token_file.read_text()
    keyboard("N")
    assert UserController(session).login() is None
    assert token_file.read_text() == before
    assert "déjà connecté : Gestion Test" in capsys.readouterr().out


def test_login_when_already_logged_in_can_change_account(
    session, users, keyboard, login_as
):
    login_as(users["gestion"])
    keyboard("Y", "support1@pytest.local", PASSWORD)
    controller = UserController(session)
    assert controller.login()
    assert controller.get_current_user() == users["support1"]


def test_logout_deletes_token(session, users, login_as, token_file, capsys):
    login_as(users["gestion"])
    UserController(session).logout()
    assert not token_file.exists()
    assert "déconnecté" in capsys.readouterr().out


def test_command_refused_when_not_logged_in(session, capsys):
    assert ClientController(session).list_clients() is None
    assert "pas connecté" in capsys.readouterr().out


def test_command_refused_without_permission(session, users, login_as, capsys):
    login_as(users["support1"])
    assert ClientController(session).create_client() is None
    assert "pas les droits de créer un client" in capsys.readouterr().out


def test_command_refused_when_account_deleted(session, users, login_as, capsys):
    login_as(users["support2"])
    session.delete(users["support2"])
    session.commit()
    assert ClientController(session).list_clients() is None
    assert "n'existe plus" in capsys.readouterr().out


def test_permissions_are_read_from_database(session, users, groups, login_as, capsys):
    """Un changement de département s'applique sans se reconnecter."""
    login_as(users["support1"])
    users["support1"].group = groups["commercial"]
    session.commit()
    assert ClientController(session).list_clients() is not None
