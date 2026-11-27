"""Tests d'intégration : lecture, création, modification et support des événements."""

from datetime import datetime

from crm.controllers.event import EventController


def test_list_events_and_filters(session, users, data, login_as):
    login_as(users["support1"])
    controller = EventController(session)
    assert {data["supported"], data["orphan"]} <= set(controller.list_events())
    without_support = controller.list_without_support()
    assert data["orphan"] in without_support
    assert data["supported"] not in without_support
    assert controller.list_mine() == [data["supported"]]


def test_create_event(session, users, data, keyboard, login_as):
    login_as(users["commercial1"])
    # date impossible, fin avant le début et participants invalides : redemandés
    keyboard(
        str(data["signed"].id),
        "Kevin Party",
        "32/01/2027 10:00",
        "04/06/2027 13:00",
        "04/06/2027 12:00",
        "05/06/2027 02:00",
        "Salle des fêtes",
        "-3",
        "75",
        "Ligne 1",
        "Ligne 2",
        "",
    )
    event = EventController(session).create_event()
    assert event.contract == data["signed"]
    assert event.event_start_date == datetime(2027, 6, 4, 13, 0)
    assert event.event_end_date == datetime(2027, 6, 5, 2, 0)
    assert event.attendees == 75
    assert event.notes == "Ligne 1\nLigne 2"
    assert event.support_contact is None


def test_create_event_refused_on_unsigned_contract(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["commercial1"])
    keyboard(str(data["unsigned"].id))
    assert EventController(session).create_event() is None
    assert "pas encore signé" in capsys.readouterr().out


def test_create_event_refused_for_client_of_another_commercial(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["commercial1"])
    keyboard(str(data["other"].id))
    assert EventController(session).create_event() is None
    assert "client qui n'est pas le vôtre" in capsys.readouterr().out


def test_create_event_refused_to_support(session, users, login_as, capsys):
    login_as(users["support1"])
    assert EventController(session).create_event() is None
    assert "pas les droits de créer un événement" in capsys.readouterr().out


def test_support_updates_own_event(session, users, data, keyboard, login_as):
    login_as(users["support1"])
    keyboard(
        str(data["supported"].id),
        "",
        "",
        "",
        "Marseille",
        "120",
        "Y",
        "Nouvelle note",
        "",
    )
    event = EventController(session).update_event()
    assert event.name == "Event Support Un"
    assert event.location == "Marseille"
    assert event.attendees == 120
    assert event.notes == "Nouvelle note"


def test_support_cannot_update_event_of_another_support(
    session, users, data, keyboard, login_as, capsys
):
    login_as(users["support2"])
    assert EventController(session).update_event() is None  # aucun événement
    assert "Aucun résultat" in capsys.readouterr().out
    data["orphan"].support_contact = users["support2"]
    session.commit()
    keyboard(str(data["supported"].id))
    assert EventController(session).update_event() is None
    assert data["supported"].location == "Paris"
    assert "dont vous êtes le support" in capsys.readouterr().out


def test_update_event_refused_to_gestion(session, users, login_as, capsys):
    login_as(users["gestion"])
    assert EventController(session).update_event() is None
    assert "pas les droits de modifier un événement" in capsys.readouterr().out


def test_gestion_assigns_support(session, users, data, keyboard, login_as, capsys):
    login_as(users["gestion"])
    supports = EventController(session).users.get_by_group("support")
    number = supports.index(users["support2"]) + 1
    keyboard(str(data["orphan"].id), "0", str(len(supports) + 1), str(number))
    event = EventController(session).assign_support()
    assert event.support_contact == users["support2"]
    out = capsys.readouterr().out
    assert out.index("Event Sans Support") < out.index("Event Support Un")


def test_assign_support_refused_to_support(session, users, login_as, capsys):
    login_as(users["support1"])
    assert EventController(session).assign_support() is None
    assert "pas les droits d'associer un support" in capsys.readouterr().out
