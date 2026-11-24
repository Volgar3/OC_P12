"""Saisie et affichage liés aux clients (aucune logique métier ici)."""

from crm.views.base import View


class ClientView(View):
    """Écrans des clients."""

    def show_clients(self, clients, title="Liste des clients"):
        self.show_list(title, clients, self.format_client)

    def format_client(self, client):
        """Retourne une ligne décrivant le client."""
        return (
            f"#{client.id} {client.name} ({client.enterprise_name}) | "
            f"{client.email} | {client.telephone} | "
            f"commercial : {client.commercial_contact.name}"
        )

    def ask_new_client(self, validators):
        """Demande les informations d'un nouveau client et les retourne."""
        print("Création d'un client")
        name = self.ask_until_valid("Nom complet : ", validators["name"])
        email = self.ask_until_valid("Email : ", validators["email"])
        telephone = self.ask_until_valid("Téléphone : ", validators["telephone"])
        enterprise_name = self.ask_until_valid(
            "Entreprise : ", validators["enterprise_name"]
        )
        return {
            "name": name,
            "email": email,
            "telephone": telephone,
            "enterprise_name": enterprise_name,
        }

    def ask_client_changes(self, client, validators):
        """Demande les nouvelles valeurs d'un client (Entrée seule garde la valeur
        actuelle) et les retourne."""
        print(f"Modification de « {client.name} » (Entrée pour garder la valeur)")
        name = self.ask_optional("Nom complet", client.name, validators["name"])
        email = self.ask_optional("Email", client.email, validators["email"])
        telephone = self.ask_optional(
            "Téléphone", client.telephone, validators["telephone"]
        )
        enterprise_name = self.ask_optional(
            "Entreprise", client.enterprise_name, validators["enterprise_name"]
        )
        return {
            "name": name,
            "email": email,
            "telephone": telephone,
            "enterprise_name": enterprise_name,
        }

    def show_client_created(self, client):
        print(f"Client « {client.name} » créé (n° {client.id}).")

    def show_client_updated(self, client):
        print(f"Client « {client.name} » modifié.")
