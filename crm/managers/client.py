"""Accès aux clients (table `clients`)."""

from sqlalchemy import select

from crm.managers.base import Manager
from crm.models import Client


class ClientManager(Manager):
    """Lecture et écriture des clients."""

    model = Client

    def get_all(self):
        """Retourne tous les clients, triés par nom."""
        return self.session.scalars(select(Client).order_by(Client.name)).all()

    def get_by_commercial(self, user):
        """Retourne les clients dont `user` est le commercial, triés par nom."""
        query = select(Client).where(Client.commercial_contact_id == user.id)
        return self.session.scalars(query.order_by(Client.name)).all()

    def get_by_email(self, email):
        """Retourne le client ayant cet email, ou None."""
        query = select(Client).where(Client.email == email)
        return self.session.scalars(query).first()

    def add(self, name, email, telephone, enterprise_name, commercial):
        """Enregistre un client, associé au commercial `commercial`."""
        client = Client(
            name=name,
            email=email,
            telephone=telephone,
            enterprise_name=enterprise_name,
            commercial_contact=commercial,
        )
        self.session.add(client)
        self.session.commit()
        return client

    def update(self, client, name, email, telephone, enterprise_name):
        """Modifie un client ; sa date de mise à jour change automatiquement."""
        client.name = name
        client.email = email
        client.telephone = telephone
        client.enterprise_name = enterprise_name
        self.session.commit()
        return client
