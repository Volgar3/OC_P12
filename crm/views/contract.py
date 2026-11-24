"""Saisie et affichage liés aux contrats (aucune logique métier ici)."""

from crm.views.base import DATE_FORMAT, View
from crm.views.client import ClientView


class ContractView(View):
    """Écrans des contrats."""

    def __init__(self):
        self.client_view = ClientView()

    def show_clients(self, clients, title):
        """Affiche des clients (pour choisir celui du contrat)."""
        self.client_view.show_clients(clients, title)

    def show_contracts(self, contracts, title="Liste des contrats"):
        self.show_list(title, contracts, self.format_contract)

    def format_contract(self, contract):
        """Retourne une ligne décrivant le contrat."""
        status = "signé" if contract.is_signed else "non signé"
        return (
            f"#{contract.id} client : {contract.client.name} "
            f"total : {contract.total_amount} € "
            f"reste : {contract.remaining_amount} € | {status} "
            f"créé le {contract.created_at:{DATE_FORMAT}} | "
            f"commercial : {contract.client.commercial_contact.name}"
        )

    def ask_new_contract(self, client, validators):
        """Demande les montants et le statut d'un nouveau contrat et les retourne."""
        print(f"Création d'un contrat pour « {client.name} »")
        total = self.ask_until_valid("Montant total (€) : ", validators["total"])
        remaining = self.ask_until_valid(
            "Reste à payer (€) : ", validators["remaining"], total
        )
        is_signed = self.ask_confirmation("Contrat signé ?")
        return {
            "total_amount": total,
            "remaining_amount": remaining,
            "is_signed": is_signed,
        }

    def ask_contract_changes(self, contract, validators):
        """Demande les nouvelles valeurs d'un contrat (Entrée seule garde la valeur
        actuelle), client compris, et les retourne."""
        print(f"Modification du contrat #{contract.id} (Entrée pour garder la valeur)")
        client = self.ask_optional(
            "N° client",
            contract.client,
            validators["client"],
            shown=f"#{contract.client.id} {contract.client.name}",
        )
        total = self.ask_optional(
            "Montant total (€)", contract.total_amount, validators["total"]
        )
        remaining = self.ask_optional(
            "Reste à payer (€)",
            min(contract.remaining_amount, total),
            validators["remaining"],
            total,
        )
        status = "oui" if contract.is_signed else "non"
        is_signed = self.ask_confirmation(
            f"Contrat signé ? [{status}]", default=contract.is_signed
        )
        return {
            "client": client,
            "total_amount": total,
            "remaining_amount": remaining,
            "is_signed": is_signed,
        }

    def show_contract_created(self, contract):
        print(f"Contrat #{contract.id} créé pour « {contract.client.name} ».")

    def show_contract_updated(self, contract):
        print(f"Contrat #{contract.id} modifié.")
