"""Logique métier des clients : relie la vue et les managers."""

import re

from crm.controllers.base import Controller, require_permission
from crm.exceptions import ValidationError
from crm.managers.client import ClientManager
from crm.views.client import ClientView

NAME_MAX_LENGTH = 100
TELEPHONE_PATTERN = re.compile(r"^\+?[\d ]+$")
TELEPHONE_MIN_DIGITS = 6
TELEPHONE_MAX_LENGTH = 20


class ClientController(Controller):
    """Gestion des clients."""

    def __init__(self, session, view=None):
        super().__init__(session)
        self.clients = ClientManager(session)
        self.view = view or ClientView()

    @require_permission("read_clients")
    def list_clients(self):
        """Affiche tous les clients."""
        clients = self.clients.get_all()
        self.view.show_clients(clients)
        return clients

    @require_permission("create_own_client")
    def create_client(self):
        """Demande les informations à la vue puis crée le client, associé au
        commercial connecté."""
        data = self.view.ask_new_client(
            validators={
                "name": self.validate_name,
                "email": self.validate_email,
                "telephone": self.validate_telephone,
                "enterprise_name": self.validate_enterprise_name,
            }
        )
        try:
            client = self.register(**data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        self.view.show_client_created(client)
        return client

    def register(self, name, email, telephone, enterprise_name):
        """Vérifie toutes les données puis enregistre le client."""
        self.validate_name(name)
        self.validate_email(email)
        self.validate_telephone(telephone)
        self.validate_enterprise_name(enterprise_name)
        return self.clients.add(
            name, email, telephone, enterprise_name, self.current_user
        )

    @require_permission("update_own_client")
    def update_client(self):
        """Demande quel client modifier (un des siens), puis ses nouvelles
        valeurs."""
        clients = self.clients.get_by_commercial(self.current_user)
        self.view.show_clients(clients, "Vos clients")
        if not clients:
            return None
        client = self.find(self.clients, "client")
        if client is None:
            return None
        if client.commercial_contact_id != self.current_user.id:
            self.view.show_error("vous ne pouvez modifier que vos propres clients.")
            return None
        data = self.view.ask_client_changes(
            client,
            validators={
                "name": self.validate_name,
                "email": lambda email: self.validate_email(email, client),
                "telephone": self.validate_telephone,
                "enterprise_name": self.validate_enterprise_name,
            },
        )
        try:
            client = self.change(client, **data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        self.view.show_client_updated(client)
        return client

    def change(self, client, name, email, telephone, enterprise_name):
        """Vérifie toutes les nouvelles données puis modifie le client."""
        self.validate_name(name)
        self.validate_email(email, client)
        self.validate_telephone(telephone)
        self.validate_enterprise_name(enterprise_name)
        return self.clients.update(client, name, email, telephone, enterprise_name)

    def validate_name(self, name):
        """Lève ValidationError si le nom est vide ou trop long, sinon le
        retourne."""
        return self.validate_text(name, "le nom", NAME_MAX_LENGTH)

    def validate_enterprise_name(self, enterprise_name):
        """Lève ValidationError si l'entreprise est vide ou trop longue, sinon la
        retourne."""
        return self.validate_text(enterprise_name, "l'entreprise", NAME_MAX_LENGTH)

    def validate_email(self, email, client=None):
        """Lève ValidationError si l'email est mal formé ou déjà utilisé par un
        autre client que `client`, sinon le retourne."""
        self.validate_email_format(email)
        owner = self.clients.get_by_email(email)
        if owner and owner is not client:
            raise ValidationError(f"l'email « {email} » est déjà utilisé.")
        return email

    def validate_telephone(self, telephone):
        """Lève ValidationError si le téléphone n'a pas un format accepté
        (« + » facultatif, chiffres et espaces), sinon le retourne."""
        digits = sum(char.isdigit() for char in telephone)
        if (
            not TELEPHONE_PATTERN.match(telephone)
            or digits < TELEPHONE_MIN_DIGITS
            or len(telephone) > TELEPHONE_MAX_LENGTH
        ):
            raise ValidationError(
                f"« {telephone} » n'est pas un téléphone valide "
                "(ex. : +678 123 456 78)."
            )
        return telephone
