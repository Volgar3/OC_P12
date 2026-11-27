"""Logique métier des contrats : relie la vue et les managers."""

from decimal import Decimal, InvalidOperation

from crm.controllers.base import Controller, require_permission
from crm.exceptions import ValidationError
from crm.managers.client import ClientManager
from crm.managers.contract import ContractManager
from crm.sentry import log_event
from crm.views.contract import ContractView

AMOUNT_MAX = Decimal("99999999.99")
CENT = Decimal("0.01")


class ContractController(Controller):
    """Gestion des contrats."""

    def __init__(self, session, view=None):
        super().__init__(session)
        self.contracts = ContractManager(session)
        self.clients = ClientManager(session)
        self.view = view or ContractView()

    @require_permission("read_contracts")
    def list_contracts(self):
        """Affiche tous les contrats."""
        contracts = self.contracts.get_all()
        self.view.show_contracts(contracts)
        return contracts

    @require_permission("read_contracts")
    def list_unsigned(self):
        """Affiche les contrats pas encore signés."""
        contracts = self.contracts.get_unsigned()
        self.view.show_contracts(contracts, "Contrats non signés")
        return contracts

    @require_permission("read_contracts")
    def list_not_fully_paid(self):
        """Affiche les contrats pas entièrement payés."""
        contracts = self.contracts.get_not_fully_paid()
        self.view.show_contracts(contracts, "Contrats pas entièrement payés")
        return contracts

    @require_permission("create_contract")
    def create_contract(self):
        """Demande pour quel client créer le contrat, puis ses montants et son
        statut."""
        clients = self.clients.get_all()
        self.view.show_clients(clients, "Clients")
        if not clients:
            return None
        client = self.find(self.clients, "client")
        if client is None:
            return None
        data = self.view.ask_new_contract(
            client,
            validators={
                "total": self.validate_amount,
                "remaining": self.validate_remaining,
            },
        )
        try:
            contract = self.register(client, **data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        if contract.is_signed:
            self.log_signature(contract)
        self.view.show_contract_created(contract)
        return contract

    def register(self, client, total_amount, remaining_amount, is_signed):
        """Vérifie les montants puis enregistre le contrat."""
        self.check_amounts(total_amount, remaining_amount)
        return self.contracts.add(client, total_amount, remaining_amount, is_signed)

    @require_permission("update_contract", "update_own_contract")
    def update_contract(self):
        """Demande quel contrat modifier puis ses nouvelles valeurs, client compris.

        La gestion modifie tous les contrats ; un commercial seulement ceux de
        ses clients."""
        if self.has_permission(self.current_user, "update_contract"):
            contracts = self.contracts.get_all()
        else:
            contracts = self.contracts.get_by_commercial(self.current_user)
        self.view.show_contracts(contracts, "Contrats modifiables")
        if not contracts:
            return None
        contract = self.find(self.contracts, "contrat")
        if contract is None:
            return None
        try:
            self.check_client_access(contract.client)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        data = self.view.ask_contract_changes(
            contract,
            validators={
                "client": self.validate_client,
                "total": self.validate_amount,
                "remaining": self.validate_remaining,
            },
        )
        was_signed = contract.is_signed
        try:
            contract = self.change(contract, **data)
        except ValidationError as error:
            self.view.show_error(error)
            return None
        if contract.is_signed and not was_signed:
            self.log_signature(contract)
        self.view.show_contract_updated(contract)
        return contract

    def change(self, contract, client, total_amount, remaining_amount, is_signed):
        """Vérifie toutes les nouvelles données puis modifie le contrat."""
        self.check_client_access(client)
        self.check_amounts(total_amount, remaining_amount)
        return self.contracts.update(
            contract, client, total_amount, remaining_amount, is_signed
        )

    def log_signature(self, contract):
        """Journalise dans Sentry la signature du contrat et son auteur."""
        log_event(
            "Contrat signé",
            contract_id=contract.id,
            client_id=contract.client.id,
            total_amount=str(contract.total_amount),
            author_id=self.current_user.id,
        )

    def check_client_access(self, client):
        """Lève ValidationError si le collaborateur connecté n'a pas le droit de
        gérer les contrats de `client` (ni gestion, ni son commercial)."""
        if self.has_permission(self.current_user, "update_contract"):
            return
        if client.commercial_contact_id != self.current_user.id:
            raise ValidationError(
                "ce contrat concerne un client qui n'est pas le vôtre."
            )

    def validate_client(self, text):
        """Retourne le client ayant ce numéro, si le collaborateur connecté peut
        lui associer le contrat ; sinon lève ValidationError."""
        number = text.lstrip("#")
        client = self.clients.get_by_id(int(number)) if number.isdecimal() else None
        if client is None:
            raise ValidationError(f"aucun client n° « {text} ».")
        self.check_client_access(client)
        return client

    def validate_amount(self, text):
        """Convertit `text` (« 1500 », « 1500.50 » ou « 1500,50 ») en montant et
        le retourne ; lève ValidationError s'il est invalide."""
        try:
            amount = Decimal(text.replace(",", "."))
        except InvalidOperation:
            raise ValidationError(f"« {text} » n'est pas un montant.") from None
        return self.check_amount(amount)

    def validate_remaining(self, text, total):
        """Comme validate_amount, en vérifiant en plus que le reste à payer ne
        dépasse pas `total`."""
        remaining = self.validate_amount(text)
        self.check_amounts(total, remaining)
        return remaining

    def check_amount(self, amount):
        """Lève ValidationError si le montant est négatif, trop grand ou a plus de
        deux décimales, sinon le retourne."""
        if not amount.is_finite() or amount < 0 or amount > AMOUNT_MAX:
            raise ValidationError(f"le montant doit être entre 0 et {AMOUNT_MAX} €.")
        if amount != amount.quantize(CENT):
            raise ValidationError("le montant ne peut avoir que deux décimales.")
        return amount

    def check_amounts(self, total, remaining):
        """Lève ValidationError si un montant est invalide ou si le reste à payer
        dépasse le montant total."""
        self.check_amount(total)
        self.check_amount(remaining)
        if remaining > total:
            raise ValidationError(
                f"le reste à payer ({remaining} €) dépasse le montant total "
                f"({total} €)."
            )
