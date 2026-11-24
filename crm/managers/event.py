"""Accès aux événements (table `events`)."""

from sqlalchemy import select

from crm.managers.base import Manager
from crm.models import Event


class EventManager(Manager):
    """Lecture et écriture des événements."""

    model = Event

    def get_all(self):
        """Retourne tous les événements, par date de début."""
        query = select(Event).order_by(Event.event_start_date)
        return self.session.scalars(query).all()

    def get_without_support(self):
        """Retourne les événements auxquels aucun support n'est associé."""
        query = select(Event).where(Event.support_contact_id.is_(None))
        return self.session.scalars(query.order_by(Event.event_start_date)).all()

    def get_all_unassigned_first(self):
        """Retourne tous les événements, ceux sans support en premier, puis par
        date de début."""
        query = select(Event).order_by(
            Event.support_contact_id.is_not(None), Event.event_start_date
        )
        return self.session.scalars(query).all()

    def get_by_support(self, user):
        """Retourne les événements dont `user` est le support."""
        query = select(Event).where(Event.support_contact_id == user.id)
        return self.session.scalars(query.order_by(Event.event_start_date)).all()

    def add(self, contract, name, start, end, location, attendees, notes):
        """Enregistre un événement (sans support : la gestion l'associera)."""
        event = Event(
            contract=contract,
            name=name,
            event_start_date=start,
            event_end_date=end,
            location=location,
            attendees=attendees,
            notes=notes,
        )
        self.session.add(event)
        self.session.commit()
        return event

    def update(self, event, name, start, end, location, attendees, notes):
        """Modifie les informations d'un événement."""
        event.name = name
        event.event_start_date = start
        event.event_end_date = end
        event.location = location
        event.attendees = attendees
        event.notes = notes
        self.session.commit()
        return event

    def assign_support(self, event, support):
        """Associe le collaborateur `support` à l'événement."""
        event.support_contact = support
        self.session.commit()
        return event
