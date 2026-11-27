"""Tests de la ligne de commande (click) et de la capture des erreurs (Sentry)."""

import pytest
from click.testing import CliRunner

import epicevents


def test_help_lists_session_commands_and_entities():
    result = CliRunner().invoke(epicevents.build_cli(), ["-h"])
    assert result.exit_code == 0
    for command in ["login", "logout", "user", "client", "contract", "event"]:
        assert command in result.output


def test_entity_help_lists_its_actions():
    result = CliRunner().invoke(epicevents.build_cli(), ["event", "--help"])
    assert result.exit_code == 0
    for action in ["list", "no-support", "mine", "create", "update", "assign"]:
        assert action in result.output


def test_unknown_command_is_refused():
    result = CliRunner().invoke(epicevents.build_cli(), ["contract", "delete"])
    assert result.exit_code != 0


def test_command_calls_controller_method(monkeypatch):
    calls = []

    class FakeController:
        def __init__(self, session):
            calls.append("init")

        def list_clients(self):
            calls.append("list_clients")

    monkeypatch.setitem(
        epicevents.ENTITY_COMMANDS,
        "client",
        (FakeController, "", {"list": ("list_clients", "")}),
    )
    result = CliRunner().invoke(epicevents.build_cli(), ["client", "list"])
    assert result.exit_code == 0
    assert calls == ["init", "list_clients"]


class BrokenController:
    def __init__(self, session):
        pass

    def crash(self):
        raise RuntimeError("panne simulée")


def test_unexpected_error_is_sent_to_sentry(monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(epicevents, "is_active", lambda: True)
    monkeypatch.setattr(epicevents, "log_exception", sent.append)
    command = epicevents.make_command("crash", BrokenController, "crash", "")
    with pytest.raises(SystemExit) as exit_info:
        command.callback()
    assert exit_info.value.code == 1
    assert str(sent[0]) == "panne simulée"
    assert "erreur inattendue" in capsys.readouterr().out


def test_unexpected_error_is_raised_when_sentry_is_off(monkeypatch):
    monkeypatch.setattr(epicevents, "is_active", lambda: False)
    command = epicevents.make_command("crash", BrokenController, "crash", "")
    with pytest.raises(RuntimeError, match="panne simulée"):
        command.callback()
