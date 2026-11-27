"""Point d'entrée du CRM Epic Events.

Usage :
    python epicevents.py <commande>             (login, logout)
    python epicevents.py <entité> <action>      (ex. : user create)
"""

import click

from crm.controllers.client import ClientController
from crm.controllers.contract import ContractController
from crm.controllers.event import EventController
from crm.controllers.user import UserController
from crm.database import Session
from crm.sentry import init_sentry, is_active, log_exception
from crm.views.base import View

# Commandes de session, au premier niveau : nom -> (contrôleur, méthode, aide)
SESSION_COMMANDS = {
    "login": (UserController, "login", "se connecter"),
    "logout": (UserController, "logout", "se déconnecter"),
}

# Un sous-parser par entité : entité -> (contrôleur, aide, {action: (méthode, aide)})
ENTITY_COMMANDS = {
    "user": (
        UserController,
        "gérer les collaborateurs",
        {
            "create": ("create_user", "créer un collaborateur"),
            "update": ("update_user", "modifier un collaborateur (et son mdp)"),
            "delete": ("delete_user", "supprimer un collaborateur"),
        },
    ),
    "client": (
        ClientController,
        "gérer les clients",
        {
            "list": ("list_clients", "afficher tous les clients"),
            "create": ("create_client", "créer un client (dont je suis le commercial)"),
            "update": ("update_client", "modifier un de mes clients"),
        },
    ),
    "contract": (
        ContractController,
        "gérer les contrats",
        {
            "list": ("list_contracts", "afficher tous les contrats"),
            "unsigned": ("list_unsigned", "contrats non signés"),
            "unpaid": ("list_not_fully_paid", "contrats pas entièrement payés"),
            "create": ("create_contract", "créer un contrat pour un client"),
            "update": ("update_contract", "modifier un contrat (client compris)"),
        },
    ),
    "event": (
        EventController,
        "gérer les événements",
        {
            "list": ("list_events", "afficher tous les événements"),
            "no-support": ("list_without_support", "événements sans support"),
            "mine": ("list_mine", "mes événements (dont je suis le support)"),
            "create": ("create_event", "créer un événement (contrat signé)"),
            "update": ("update_event", "modifier un de mes événements"),
            "assign": ("assign_support", "associer un support à un événement"),
        },
    ),
}


def make_command(name, controller, method, help_text):
    """Retourne une commande click qui ouvre une session puis appelle `method`
    sur un nouveau `controller`."""

    def run():
        try:
            with Session() as session:
                getattr(controller(session), method)()
        except Exception as error:
            if not is_active():
                raise
            log_exception(error)
            View().show_error("erreur inattendue, elle a été signalée à l'équipe.")
            raise SystemExit(1) from None

    return click.Command(name, callback=run, help=help_text)


def build_cli():
    """Construit la CLI : les commandes de session puis un groupe par entité."""
    cli = click.Group(
        "epicevents",
        help="CRM Epic Events",
        context_settings={"help_option_names": ["-h", "--help"]},
    )
    for name, (controller, method, help_text) in SESSION_COMMANDS.items():
        cli.add_command(make_command(name, controller, method, help_text))

    for entity, (controller, help_text, actions) in ENTITY_COMMANDS.items():
        group = click.Group(entity, help=help_text)
        for action, (method, action_help) in actions.items():
            group.add_command(make_command(action, controller, method, action_help))
        cli.add_command(group)

    return cli


if __name__ == "__main__":
    init_sentry()
    build_cli()(prog_name="epicevents")
