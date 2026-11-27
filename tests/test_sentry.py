"""Tests unitaires du module Sentry (le SDK est remplacé : rien n'est envoyé)."""

import crm.sentry as sentry


def test_sentry_stays_off_without_dsn(monkeypatch):
    calls = []
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    monkeypatch.setattr(sentry.sentry_sdk, "init", lambda **options: calls.append(1))
    assert sentry.init_sentry() is False
    assert calls == []


def test_sentry_starts_with_dsn_and_collects_no_personal_data(monkeypatch):
    options = {}
    monkeypatch.setenv("SENTRY_DSN", "https://public@example.invalid/1")
    monkeypatch.setattr(
        sentry.sentry_sdk, "init", lambda **kwargs: options.update(kwargs)
    )
    assert sentry.init_sentry() is True
    assert options["dsn"] == "https://public@example.invalid/1"
    assert options["data_collection"] == {
        "user_info": False,
        "stack_frame_variables": False,
        "database_query_data": False,
    }


def test_log_event_sends_info_message_with_details(monkeypatch):
    sent = []
    monkeypatch.setattr(
        sentry.sentry_sdk,
        "capture_message",
        lambda message, **kwargs: sent.append((message, kwargs)),
    )
    sentry.log_event("Contrat signé", contract_id=3)
    assert sent == [
        (
            "Contrat signé",
            {"level": "info", "contexts": {"details": {"contract_id": 3}}},
        )
    ]


def test_log_exception_sends_the_exception(monkeypatch):
    sent = []
    monkeypatch.setattr(sentry.sentry_sdk, "capture_exception", sent.append)
    error = RuntimeError("panne")
    sentry.log_exception(error)
    assert sent == [error]
