"""Saisie et affichage liés aux contrats (aucune logique métier ici)."""

from rich.text import Text

from crm.views.base import DATE_FORMAT, View
from crm.views.client import ClientView

CONTRACT_COLUMNS = (
    "N°",
    "Client",
    "Commercial",
    "Total",
    "Reste à payer",
    "Statut",
    "Créé le",
)


class ContractView(View):
    """Écrans des contrats."""

    def __init__(self):
        self.client_view = ClientView()

    def show_clients(self, clients, title):
        """Affiche des clients (pour choisir celui du contrat)."""
        self.client_view.show_clients(clients, title)

    def show_contracts(self, contracts, title="Liste des contrats"):
        self.show_list(title, contracts, CONTRACT_COLUMNS, self.contract_row)

    def contract_row(self, contract):
        """Retourne les cellules du contrat, dans l'ordre de CONTRACT_COLUMNS."""
        if contract.is_signed:
            status = Text("signé", style="green")
        else:
            status = Text("non signé", style="yellow")
        return (
            contract.id,
            contract.client.name,
            contract.client.commercial_contact.name,
            f"{contract.total_amount} €",
            f"{contract.remaining_amount} €",
            status,
            f"{contract.created_at:{DATE_FORMAT}}",
        )

    def ask_new_contract(self, client, validators):
        """Demande les montants et le statut d'un nouveau contrat et les retourne."""
        self.show_title(f"Création d'un contrat pour « {client.name} »")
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
        self.show_title(f"Modification du contrat n° {contract.id}")
        self.show_message("Entrée seule garde la valeur actuelle.", style="dim")
        client = self.ask_optional(
            "N° client",
            contract.client,
            validators["client"],
            shown=f"{contract.client.id} - {contract.client.name}",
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
        self.show_success(
            f"Contrat n° {contract.id} créé pour « {contract.client.name} »."
        )

    def show_contract_updated(self, contract):
        self.show_success(f"Contrat n° {contract.id} modifié.")
