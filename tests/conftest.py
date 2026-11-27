"""Fixtures communes : base de test, données, clavier simulé, token et Sentry.

Chaque test tourne dans une transaction annulée à la fin : la vraie base n'est
jamais modifiée. Les données de test sont créées dans cette transaction (emails
en @pytest.local, pour ne jamais entrer en conflit avec les vraies données)."""

from datetime import datetime
from decimal import Decimal

import pytest
from rich.console import Console
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from crm.controllers.base import Controller
from crm.database import engine
from crm.managers.token import TokenManager
from crm.managers.user import UserManager
from crm.models import Client, Contract, Event, Group
from crm.views.base import View

PASSWORD = "Test1234"


# --- environnement --------------------------------------------------------------


@pytest.fixture(autouse=True)
def wide_console(monkeypatch):
    """Console rich large : les messages ne sont pas coupés sur plusieurs lignes."""
    monkeypatch.setattr(View, "console", Console(width=250))


@pytest.fixture(autouse=True)
def token_file(monkeypatch, tmp_path):
    """Le token est écrit dans un dossier temporaire, jamais dans le vrai .token."""
    path = tmp_path / ".token"
    monkeypatch.setattr(TokenManager.__init__, "__defaults__", (path,))
    return path


@pytest.fixture(autouse=True)
def sentry_events(monkeypatch):
    """Intercepte les événements envoyés à Sentry et les retourne dans une liste."""
    events = []

    def fake_log_event(message, **details):
        events.append((message, details))

    monkeypatch.setattr("crm.controllers.user.log_event", fake_log_event)
    monkeypatch.setattr("crm.controllers.contract.log_event", fake_log_event)
    return events


@pytest.fixture
def keyboard(monkeypatch):
    """Simule le clavier : keyboard("a", "b") répond « a » puis « b » aux
    input() et getpass() successifs."""

    def type_answers(*answers):
        feed = iter(answers)

        def answer(prompt=""):
            print(prompt)  # la question s'affiche, comme dans un vrai terminal
            return next(feed)

        monkeypatch.setattr("builtins.input", answer)
        monkeypatch.setattr("crm.views.user.getpass", answer)

    return type_answers


# --- base de données ------------------------------------------------------------


@pytest.fixture(scope="session")
def connection():
    try:
        conn = engine.connect()
    except OperationalError:
        pytest.skip("base PostgreSQL injoignable (voir le README)")
    yield conn
    conn.close()


@pytest.fixture
def session(connection):
    """Session dans une transaction annulée à la fin du test."""
    transaction = connection.begin()
    db_session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db_session
    db_session.close()
    transaction.rollback()


@pytest.fixture
def groups(session):
    """Les départements créés par seed.py : {nom: Group}."""
    return {g.name: g for g in session.scalars(select(Group))}


@pytest.fixture
def users(session, groups):
    """Un collaborateur par rôle utile aux tests : {clé: User}."""
    manager = UserManager(session)
    accounts = {
        "gestion": ("Gestion Test", "gestion"),
        "commercial1": ("Commercial Un", "commercial"),
        "commercial2": ("Commercial Deux", "commercial"),
        "support1": ("Support Un", "support"),
        "support2": ("Support Deux", "support"),
    }
    return {
        key: manager.add(name, f"{key}@pytest.local", PASSWORD, groups[group])
        for key, (name, group) in accounts.items()
    }


@pytest.fixture
def data(session, users):
    """Clients, contrats et événements de test : {clé: objet}."""
    client1 = Client(
        name="Client Un",
        email="client1@pytest.local",
        telephone="+33 1 23 45 67 89",
        enterprise_name="Entreprise Un",
        commercial_contact=users["commercial1"],
    )
    client2 = Client(
        name="Client Deux",
        email="client2@pytest.local",
        telephone="+1 234 567 8901",
        enterprise_name="Entreprise Deux",
        commercial_contact=users["commercial2"],
    )
    signed = Contract(
        client=client1,
        total_amount=Decimal("1000"),
        remaining_amount=Decimal("0"),
        is_signed=True,
    )
    unsigned = Contract(
        client=client1,
        total_amount=Decimal("500"),
        remaining_amount=Decimal("500"),
        is_signed=False,
    )
    other = Contract(
        client=client2,
        total_amount=Decimal("2000"),
        remaining_amount=Decimal("1000"),
        is_signed=True,
    )
    supported = Event(
        name="Event Support Un",
        contract=signed,
        event_start_date=datetime(2027, 6, 4, 13, 0),
        event_end_date=datetime(2027, 6, 5, 2, 0),
        location="Paris",
        attendees=50,
        notes="Notes",
        support_contact=users["support1"],
    )
    orphan = Event(
        name="Event Sans Support",
        contract=other,
        event_start_date=datetime(2027, 1, 20, 19, 0),
        event_end_date=datetime(2027, 1, 20, 23, 0),
        location="Lyon",
        attendees=10,
    )
    session.add_all([client1, client2, signed, unsigned, other, supported, orphan])
    session.commit()
    return {
        "client1": client1,
        "client2": client2,
        "signed": signed,
        "unsigned": unsigned,
        "other": other,
        "supported": supported,
        "orphan": orphan,
    }


@pytest.fixture
def login_as(session):
    """login_as(user) : écrit un token valide pour `user`, comme après login."""

    def log_in(user):
        TokenManager().save(Controller(session).create_token(user))

    return log_in
