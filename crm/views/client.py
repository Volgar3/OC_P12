"""Saisie et affichage liés aux clients (aucune logique métier ici)."""

from crm.views.base import DAY_FORMAT, View

CLIENT_COLUMNS = (
    "N°",
    "Nom",
    "Entreprise",
    "Email",
    "Téléphone",
    "Commercial",
    "Créé le",
    "Mis à jour le",
)


class ClientView(View):
    """Écrans des clients."""

    def show_clients(self, clients, title="Liste des clients"):
        self.show_list(title, clients, CLIENT_COLUMNS, self.client_row)

    def client_row(self, client):
        """Retourne les cellules du client, dans l'ordre de CLIENT_COLUMNS."""
        return (
            client.id,
            client.name,
            client.enterprise_name,
            client.email,
            client.telephone,
            client.commercial_contact.name,
            f"{client.created_at:{DAY_FORMAT}}",
            f"{client.updated_at:{DAY_FORMAT}}",
        )

    def ask_new_client(self, validators):
        """Demande les informations d'un nouveau client et les retourne."""
        self.show_title("Création d'un client")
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
        self.show_title(f"Modification de « {client.name} »")
        self.show_message("Entrée seule garde la valeur actuelle.", style="dim")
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
        self.show_success(f"Client « {client.name} » créé (n° {client.id}).")

    def show_client_updated(self, client):
        self.show_success(f"Client « {client.name} » modifié.")
