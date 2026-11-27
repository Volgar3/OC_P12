"""Tests unitaires des validations : aucune base de données n'est utilisée."""

from datetime import datetime
from decimal import Decimal

import pytest

from crm.controllers.base import Controller
from crm.controllers.client import ClientController
from crm.controllers.contract import ContractController
from crm.controllers.event import EventController
from crm.controllers.user import UserController
from crm.exceptions import ValidationError


@pytest.fixture
def base():
    return Controller(session=None)


@pytest.fixture
def clients():
    return ClientController(session=None)


@pytest.fixture
def contracts():
    return ContractController(session=None)


@pytest.fixture
def events():
    return EventController(session=None)


# --- validations communes -------------------------------------------------------


def test_validate_text_returns_value(base):
    assert base.validate_text("Kevin", "le nom", 10) == "Kevin"


@pytest.mark.parametrize("text", ["", "x" * 11])
def test_validate_text_rejects_empty_or_too_long(base, text):
    with pytest.raises(ValidationError):
        base.validate_text(text, "le nom", 10)


@pytest.mark.parametrize("email", ["kevin@startup.io", "a.b-c@sub.domain.fr"])
def test_validate_email_format_accepts(base, email):
    assert base.validate_email_format(email) == email


@pytest.mark.parametrize(
    "email",
    ["", "kevin", "kevin@", "@startup.io", "a b@c.io", "a@b", "x" * 251 + "@a.io"],
)
def test_validate_email_format_rejects(base, email):
    with pytest.raises(ValidationError):
        base.validate_email_format(email)


# --- collaborateurs -------------------------------------------------------------


def test_validate_password_length():
    controller = UserController(session=None)
    assert controller.validate_password("12345678") == "12345678"
    with pytest.raises(ValidationError):
        controller.validate_password("1234567")


# --- clients --------------------------------------------------------------------


@pytest.mark.parametrize(
    "telephone", ["+678 123 456 78", "+1 234 567 8901", "+ 666 12345", "0612345678"]
)
def test_validate_telephone_accepts_formats_of_the_specification(clients, telephone):
    assert clients.validate_telephone(telephone) == telephone


@pytest.mark.parametrize(
    "telephone",
    ["abc", "12345", "+33-1-23", "06 12 34 56 78 90 12 34 56", "++33 123456"],
)
def test_validate_telephone_rejects(clients, telephone):
    with pytest.raises(ValidationError):
        clients.validate_telephone(telephone)


# --- contrats -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1500", "1500"), ("1500.50", "1500.50"), ("1500,50", "1500.50"), ("0", "0")],
)
def test_validate_amount_converts(contracts, text, expected):
    assert contracts.validate_amount(text) == Decimal(expected)


@pytest.mark.parametrize(
    "text", ["abc", "", "-5", "10,555", "100000000", "NaN", "Infinity", "1e3x"]
)
def test_validate_amount_rejects(contracts, text):
    with pytest.raises(ValidationError):
        contracts.validate_amount(text)


def test_validate_remaining_cannot_exceed_total(contracts):
    assert contracts.validate_remaining("500", Decimal("1000")) == Decimal("500")
    assert contracts.validate_remaining("1000", Decimal("1000")) == Decimal("1000")
    with pytest.raises(ValidationError):
        contracts.validate_remaining("1000.01", Decimal("1000"))


# --- événements -----------------------------------------------------------------


def test_validate_date_converts(events):
    assert events.validate_date("04/06/2027 13:00") == datetime(2027, 6, 4, 13, 0)


@pytest.mark.parametrize(
    "text", ["", "32/01/2027 10:00", "2027-06-04 13:00", "04/06/2027", "demain"]
)
def test_validate_date_rejects(events, text):
    with pytest.raises(ValidationError):
        events.validate_date(text)


def test_validate_end_date_cannot_be_before_start(events):
    start = datetime(2027, 6, 4, 13, 0)
    assert events.validate_end_date("04/06/2027 13:00", start) == start
    with pytest.raises(ValidationError):
        events.validate_end_date("04/06/2027 12:59", start)


@pytest.mark.parametrize(
    ("text", "expected"), [("0", 0), ("75", 75), ("100000", 100000)]
)
def test_validate_attendees_converts(events, text, expected):
    assert events.validate_attendees(text) == expected


@pytest.mark.parametrize("text", ["", "-3", "abc", "²", "1.5", "100001"])
def test_validate_attendees_rejects(events, text):
    with pytest.raises(ValidationError):
        events.validate_attendees(text)


def test_validate_notes(events):
    assert events.validate_notes("") is None
    assert events.validate_notes("Ligne 1\nLigne 2") == "Ligne 1\nLigne 2"
    with pytest.raises(ValidationError):
        events.validate_notes("x" * 2001)
