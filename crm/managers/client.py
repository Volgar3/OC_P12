"""Accès aux clients (table `clients`)."""

from sqlalchemy import select

from crm.managers.base import Manager
from crm.models import Client
from crm.security import email_index


def sort_by_name(clients):
    """Retourne `clients` triés par nom.

    Le nom est chiffré en base : PostgreSQL ne peut pas le trier, on trie donc
    en Python, après déchiffrement."""
    return sorted(clients, key=lambda client: client.name.casefold())


class ClientManager(Manager):
    """Lecture et écriture des clients."""

    model = Client

    def get_all(self):
        """Retourne tous les clients, triés par nom."""
        return sort_by_name(self.session.scalars(select(Client)).all())

    def get_by_commercial(self, user):
        """Retourne les clients dont `user` est le commercial, triés par nom."""
        query = select(Client).where(Client.commercial_contact_id == user.id)
        return sort_by_name(self.session.scalars(query).all())

    def get_by_email(self, email):
        """Retourne le client ayant cet email (casse ignorée), ou None.

        L'email est chiffré : on cherche donc par son empreinte HMAC."""
        query = select(Client).where(Client.email_index == email_index(email))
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
