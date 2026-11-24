"""Accès aux contrats (table `contracts`)."""

from sqlalchemy import select

from crm.managers.base import Manager
from crm.models import Client, Contract


class ContractManager(Manager):
    """Lecture et écriture des contrats."""

    model = Contract

    def get_all(self):
        """Retourne tous les contrats, du plus ancien au plus récent."""
        return self.session.scalars(select(Contract).order_by(Contract.id)).all()

    def get_unsigned(self):
        """Retourne les contrats qui ne sont pas encore signés."""
        query = select(Contract).where(Contract.is_signed.is_(False))
        return self.session.scalars(query.order_by(Contract.id)).all()

    def get_not_fully_paid(self):
        """Retourne les contrats dont il reste un montant à payer."""
        query = select(Contract).where(Contract.remaining_amount > 0)
        return self.session.scalars(query.order_by(Contract.id)).all()

    def get_by_commercial(self, user):
        """Retourne les contrats des clients dont `user` est le commercial."""
        query = (
            select(Contract)
            .join(Contract.client)
            .where(Client.commercial_contact_id == user.id)
        )
        return self.session.scalars(query.order_by(Contract.id)).all()

    def get_signed_by_commercial(self, user):
        """Retourne les contrats signés des clients dont `user` est le
        commercial."""
        query = (
            select(Contract)
            .join(Contract.client)
            .where(Client.commercial_contact_id == user.id)
            .where(Contract.is_signed.is_(True))
        )
        return self.session.scalars(query.order_by(Contract.id)).all()

    def add(self, client, total_amount, remaining_amount, is_signed):
        """Enregistre un contrat pour `client`."""
        contract = Contract(
            client=client,
            total_amount=total_amount,
            remaining_amount=remaining_amount,
            is_signed=is_signed,
        )
        self.session.add(contract)
        self.session.commit()
        return contract

    def update(self, contract, client, total_amount, remaining_amount, is_signed):
        """Modifie un contrat, client compris."""
        contract.client = client
        contract.total_amount = total_amount
        contract.remaining_amount = remaining_amount
        contract.is_signed = is_signed
        self.session.commit()
        return contract
