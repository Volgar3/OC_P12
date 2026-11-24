"""Saisie et affichage liés aux événements (aucune logique métier ici)."""

from crm.exceptions import ValidationError
from crm.views.base import DATE_FORMAT, View
from crm.views.contract import ContractView

DATE_HINT = "jj/mm/aaaa hh:mm"


class EventView(View):
    """Écrans des événements."""

    def __init__(self):
        self.contract_view = ContractView()

    def show_contracts(self, contracts, title):
        """Affiche des contrats (pour choisir celui de l'événement)."""
        self.contract_view.show_contracts(contracts, title)

    def show_events(self, events, title="Liste des événements"):
        self.show_list(title, events, self.format_event)

    def format_event(self, event):
        """Retourne une ligne décrivant l'événement."""
        support = event.support_contact.name if event.support_contact else "aucun"
        return (
            f"#{event.id} {event.name} | contrat #{event.contract.id} "
            f"(client : {event.contract.client.name}) | "
            f"du {event.event_start_date:{DATE_FORMAT}} "
            f"au {event.event_end_date:{DATE_FORMAT}} -> {event.location} "
            f"{event.attendees} participants / support : {support}"
        )

    def ask_new_event(self, contract, validators):
        """Demande les informations d'un nouvel événement et les retourne."""
        print(f"Création d'un événement (contrat #{contract.id})")
        name = self.ask_until_valid("Nom : ", validators["name"])
        start = self.ask_until_valid(f"Début ({DATE_HINT}) : ", validators["start"])
        end = self.ask_until_valid(f"Fin ({DATE_HINT}) : ", validators["end"], start)
        location = self.ask_until_valid("Lieu : ", validators["location"])
        attendees = self.ask_until_valid("Participants : ", validators["attendees"])
        notes = self.ask_notes(validators["notes"])
        return {
            "name": name,
            "start": start,
            "end": end,
            "location": location,
            "attendees": attendees,
            "notes": notes,
        }

    def ask_event_changes(self, event, validators):
        """Demande les nouvelles valeurs d'un événement (Entrée seule garde la
        valeur actuelle) et les retourne."""
        print(f"Modification de « {event.name} » (Entrée pour garder la valeur)")
        name = self.ask_optional("Nom", event.name, validators["name"])
        start = self.ask_optional(
            "Début",
            event.event_start_date,
            validators["start"],
            shown=f"{event.event_start_date:{DATE_FORMAT}}",
        )
        current_end = max(event.event_end_date, start)
        end = self.ask_optional(
            "Fin",
            current_end,
            validators["end"],
            start,
            shown=f"{current_end:{DATE_FORMAT}}",
        )
        location = self.ask_optional("Lieu", event.location, validators["location"])
        attendees = self.ask_optional(
            "Participants", event.attendees, validators["attendees"]
        )
        notes = event.notes
        print(f"Notes actuelles :\n{notes or '(aucune)'}")
        if self.ask_confirmation("Changer les notes ?"):
            notes = self.ask_notes(validators["notes"])
        return {
            "name": name,
            "start": start,
            "end": end,
            "location": location,
            "attendees": attendees,
            "notes": notes,
        }

    def ask_notes(self, validate):
        """Demande des notes sur plusieurs lignes (ligne vide pour terminer)
        jusqu'à ce qu'elles soient valides."""
        is_valid = False
        while not is_valid:
            print("Notes (ligne vide pour terminer) :")
            lines = []
            while line := input().rstrip():
                lines.append(line)
            try:
                notes = validate("\n".join(lines))
                is_valid = True
            except ValidationError as error:
                self.show_error(error)
        return notes

    def show_event_created(self, event):
        print(f"Événement « {event.name} » créé (n° {event.id}).")

    def show_event_updated(self, event):
        print(f"Événement « {event.name} » modifié.")

    def show_support_assigned(self, event):
        print(
            f"« {event.support_contact.name} » est le support de "
            f"l'événement « {event.name} »."
        )
