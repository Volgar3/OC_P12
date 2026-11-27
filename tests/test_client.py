"""Tests d'intégration : lecture, création et modification des clients."""

from crm.controllers.client import ClientController


def test_list_clients_for_every_department(session, users, data, login_as, capsys):
    login_as(users["support1"])
    clients = ClientController(session).list_clients()
    assert data["client1"] in clients and data["client2"] in clients
    assert "Client Un" in capsys.readouterr().out


def test_create_client_is_linked_to_the_commercial(
    session, users, data, keyboard, login_as
):
    login_as(users["commercial1"])
    # email déjà pris puis téléphone invalide : redemandés
    keyboard(
        "Kevin Casey",
        "client1@pytest.local",
        "kevin@pytest.local",
        "abc",
        "+678 123 456 78",
        "Cool Startup LLC",
    )
    client = ClientController(session).create_client()
    assert client.commercial_contact == users["commercial1"]
    assert client.telephone == "+678 123 456 78"
    assert client.created_at is not None


def test_create_client_refused_to_gestion(session, users, login_as, capsys):
    login_as(users["gestion"])
    assert ClientController(session).create_client() is None
    assert "pas les droits de créer un client" in capsys.readouterr().out


def test_update_own_client_lists_only_own_clients(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["commercial1"])
    keyboard(f"#{data['client1'].id}", "", "", "+1 234 567 8901", "Nouvelle SAS")
    client = ClientController(session).update_client()
    assert client.name == "Client Un"
    assert client.telephone == "+1 234 567 8901"
    assert client.enterprise_name == "Nouvelle SAS"
    out = capsys.readouterr().out
    assert "Vos clients" in out and "Client Deux" not in out


def test_update_client_of_another_commercial_refused(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["commercial1"])
    keyboard(str(data["client2"].id))
    assert ClientController(session).update_client() is None
    assert data["client2"].enterprise_name == "Entreprise Deux"
    assert "vos propres clients" in capsys.readouterr().out


def test_update_client_unknown_number(session, users, data, keyboard, login_as, capsys):
    login_as(users["commercial1"])
    keyboard("abc")
    assert ClientController(session).update_client() is None
    assert "aucun client" in capsys.readouterr().out


def test_update_client_without_any_client(session, users, keyboard, login_as, capsys):
    login_as(users["commercial2"])  # aucun client sans la fixture `data`
    assert ClientController(session).update_client() is None
    assert "Aucun résultat" in capsys.readouterr().out
