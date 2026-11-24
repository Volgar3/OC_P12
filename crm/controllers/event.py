"""Logique métier des événements : relie la vue et les managers."""

from datetime import datetime

from crm.controllers.base import Controller, require_permission
from crm.exceptions import ValidationError
from crm.managers.contract import ContractManager
from crm.managers.event import EventManager
from crm.views.base import DATE_FORMAT
from crm.views.event import DATE_HINT, EventView

NAME_MAX_LENGTH = 100
LOCATION_MAX_LENGTH = 255
NOTES_MAX_LENGTH = 2000
ATTENDEES_MAX = 100_000
SUPPORT_GROUP = "support"


class EventController(Controller):
    """Gestion des événements."""

    def __init__(self, session, view=None):
        super().__init__(session)
        self.events = EventManager(session)
        self.contracts = ContractManager(session)
        self.view = view or EventView()

    @require_permission("read_events")
    def list_events(self):
        """Affiche tous les événements."""
        events = self.events.get_all()
        self.view.show_events(events)
        return events

    @require_permission("read_events")
    def list_without_support(self):
        """Affiche les événements sans support associé."""
        events = self.events.get_without_support()
        self.view.show_events(events, "Événements sans support")
        return events

    @require_permission("read_events")
    def list_mine(self):
        """Affiche les événements dont le collaborateur connecté est le support."""
        events = self.events.get_by_support(self.current_user)
        self.view.show_events(events, f"Événements de {self.current_user.name}")
        return events

    @require_permission("create_event")
    def create_event(self):
        """Demande pour quel contrat créer l'événement (signé, d'un de ses
        clients), puis ses informations."""
        contracts = self.contracts.get_signed_by_commercial(self.current_user)
        self.view.show_contracts(contracts, "Vos contrats signés")
        if not contracts:
            return None
        contract = self.find(self.contracts, "contrat")
        if contract is None:
            return None
        if contract.client.commercial_contact_id != self.current_user.id:
            self.view.show_error(
                "Ce contrat concerne un client qui n'est pas le vôtre."
            )
            return None
        if not contract.is_signed:
            self.view.show_error("Ce contrat n'est pas encore signé.")
            return None
        data = self.view.ask_new_event(contract, validators=self.validators())
        try:
            event = self.register(contract, **data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        self.view.show_event_created(event)
        return event

    def register(self, contract, name, start, end, location, attendees, notes):
        """Vérifie toutes les données puis enregistre l'événement."""
        self.check_event(name, start, end, location, attendees, notes)
        return self.events.add(contract, name, start, end, location, attendees, notes)

    @require_permission("update_own_event")
    def update_event(self):
        """Demande quel événement modifier (un de ceux dont on est le support),
        puis ses nouvelles valeurs."""
        events = self.events.get_by_support(self.current_user)
        self.view.show_events(events, "Vos événements")
        if not events:
            return None
        event = self.find(self.events, "événement")
        if event is None:
            return None
        if event.support_contact_id != self.current_user.id:
            self.view.show_error(
                "Vous ne pouvez modifier que les événements dont vous êtes le support."
            )
            return None
        data = self.view.ask_event_changes(event, validators=self.validators())
        try:
            event = self.change(event, **data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        self.view.show_event_updated(event)
        return event

    def change(self, event, name, start, end, location, attendees, notes):
        """Vérifie toutes les nouvelles données puis modifie l'événement."""
        self.check_event(name, start, end, location, attendees, notes)
        return self.events.update(event, name, start, end, location, attendees, notes)

    @require_permission("update_event")
    def assign_support(self):
        """Demande quel événement modifier puis le collaborateur support à lui
        associer."""
        events = self.events.get_all_unassigned_first()
        self.view.show_events(events, "Événements (sans support en premier)")
        if not events:
            return None
        event = self.find(self.events, "événement")
        if event is None:
            return None
        supports = self.users.get_by_group(SUPPORT_GROUP)
        if not supports:
            self.view.show_error("Aucun collaborateur dans le département support.")
            return None
        support = self.view.ask_choice(
            "Support", supports, current=event.support_contact
        )
        if support.group.name != SUPPORT_GROUP:
            self.view.show_error(
                f"« {support.name} » n'est pas du département support."
            )
            return None
        event = self.events.assign_support(event, support)
        self.view.show_support_assigned(event)
        return event

    def validators(self):
        """Retourne les fonctions de vérification de chaque champ, pour la vue."""
        return {
            "name": self.validate_name,
            "start": self.validate_date,
            "end": self.validate_end_date,
            "location": self.validate_location,
            "attendees": self.validate_attendees,
            "notes": self.validate_notes,
        }

    def check_event(self, name, start, end, location, attendees, notes):
        """Lève ValidationError si une des données de l'événement est invalide."""
        self.validate_name(name)
        self.check_dates(start, end)
        self.validate_location(location)
        self.check_attendees(attendees)
        self.validate_notes(notes or "")

    def validate_name(self, name):
        """Lève ValidationError si le nom est vide ou trop long, sinon le
        retourne."""
        return self.validate_text(name, "le nom", NAME_MAX_LENGTH)

    def validate_location(self, location):
        """Lève ValidationError si le lieu est vide ou trop long, sinon le
        retourne."""
        return self.validate_text(location, "le lieu", LOCATION_MAX_LENGTH)

    def validate_date(self, text):
        """Convertit `text` (jj/mm/aaaa hh:mm) en date et la retourne ; lève
        ValidationError si le format est faux."""
        try:
            return datetime.strptime(text, DATE_FORMAT)
        except ValueError:
            raise ValidationError(
                f"« {text} » n'est pas une date valide ({DATE_HINT})."
            ) from None

    def validate_end_date(self, text, start):
        """Comme validate_date, en vérifiant en plus que la fin n'est pas avant
        `start`."""
        end = self.validate_date(text)
        self.check_dates(start, end)
        return end

    def check_dates(self, start, end):
        """Lève ValidationError si la fin est avant le début."""
        if end < start:
            raise ValidationError("la fin ne peut pas être avant le début.")

    def validate_attendees(self, text):
        """Convertit `text` en nombre de participants et le retourne ; lève
        ValidationError s'il est invalide."""
        if not text.isdecimal():
            raise ValidationError(f"« {text} » n'est pas un nombre de participants.")
        return self.check_attendees(int(text))

    def check_attendees(self, attendees):
        """Lève ValidationError si le nombre de participants est hors limites,
        sinon le retourne."""
        if not 0 <= attendees <= ATTENDEES_MAX:
            raise ValidationError(
                f"le nombre de participants doit être entre 0 et {ATTENDEES_MAX}."
            )
        return attendees

    def validate_notes(self, notes):
        """Lève ValidationError si les notes sont trop longues ; retourne les notes,
        ou None si elles sont vides."""
        if len(notes) > NOTES_MAX_LENGTH:
            raise ValidationError(
                f"les notes ne doivent pas dépasser {NOTES_MAX_LENGTH} caractères."
            )
        return notes or None
