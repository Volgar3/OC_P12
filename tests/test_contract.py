"""Tests d'intégration : lecture, création et modification des contrats."""

from decimal import Decimal

from crm.controllers.contract import ContractController


def test_list_contracts_and_filters(session, users, data, login_as):
    login_as(users["support1"])
    controller = ContractController(session)
    assert {data["signed"], data["unsigned"], data["other"]} <= set(
        controller.list_contracts()
    )
    unsigned = controller.list_unsigned()
    assert data["unsigned"] in unsigned and data["signed"] not in unsigned
    unpaid = controller.list_not_fully_paid()
    assert data["other"] in unpaid and data["signed"] not in unpaid


def test_create_contract(session, users, data, keyboard, login_as, sentry_events):
    login_as(users["gestion"])
    # montants invalides puis reste supérieur au total : redemandés
    keyboard(str(data["client2"].id), "-5", "10,555", "1500,50", "2000", "500", "")
    contract = ContractController(session).create_contract()
    assert contract.client == data["client2"]
    assert contract.total_amount == Decimal("1500.50")
    assert contract.remaining_amount == Decimal("500")
    assert not contract.is_signed
    assert sentry_events == []  # pas signé : rien n'est journalisé


def test_create_signed_contract_is_logged(
    session, users, data, keyboard, login_as, sentry_events
):
    login_as(users["gestion"])
    keyboard(str(data["client1"].id), "100", "0", "Y")
    contract = ContractController(session).create_contract()
    assert sentry_events[0][0] == "Contrat signé"
    assert sentry_events[0][1]["contract_id"] == contract.id


def test_create_contract_refused_to_commercial(session, users, login_as, capsys):
    login_as(users["commercial1"])
    assert ContractController(session).create_contract() is None
    assert "pas les droits de créer un contrat" in capsys.readouterr().out


def test_commercial_signs_contract_of_own_client(
    session, users, data, keyboard, login_as, capsys, sentry_events
):
    login_as(users["commercial1"])
    # un client d'un autre commercial est refusé, puis Entrée garde le client
    keyboard(str(data["unsigned"].id), str(data["client2"].id), "", "", "100", "Y")
    contract = ContractController(session).update_contract()
    assert contract.client == data["client1"]
    assert contract.remaining_amount == Decimal("100")
    assert contract.is_signed
    out = capsys.readouterr().out
    assert "client qui n'est pas le vôtre" in out
    listed = out.split("Contrats modifiables")[1].split("N° contrat")[0]
    assert "Client Un" in listed and "Client Deux" not in listed
    assert [event[0] for event in sentry_events] == ["Contrat signé"]


def test_resaving_signed_contract_is_not_logged_again(
    session, users, data, keyboard, login_as, sentry_events
):
    login_as(users["gestion"])
    keyboard(str(data["signed"].id), "", "", "", "")
    contract = ContractController(session).update_contract()
    assert contract.is_signed
    assert sentry_events == []


def test_gestion_can_move_contract_to_any_client(
    session, users, data, keyboard, login_as
):
    login_as(users["gestion"])
    keyboard(str(data["unsigned"].id), str(data["client2"].id), "", "", "")
    contract = ContractController(session).update_contract()
    assert contract.client == data["client2"]


def test_commercial_cannot_update_contract_of_another_commercial(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["commercial2"])
    keyboard(str(data["unsigned"].id))
    assert ContractController(session).update_contract() is None
    assert not data["unsigned"].is_signed
    assert "client qui n'est pas le vôtre" in capsys.readouterr().out


def test_lowering_total_caps_remaining_amount(session, users, data, keyboard, login_as):
    login_as(users["gestion"])
    keyboard(str(data["other"].id), "", "800", "", "")
    contract = ContractController(session).update_contract()
    assert contract.total_amount == Decimal("800")
    assert contract.remaining_amount == Decimal("800")
