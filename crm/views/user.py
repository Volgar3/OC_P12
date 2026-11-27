from getpass import getpass

from crm.exceptions import ValidationError
from crm.views.base import View

USER_COLUMNS = ("N°", "Nom", "Email", "Département")


class UserView(View):
    """Écrans des collaborateurs."""

    def show_users(self, users, title="Collaborateurs"):
        self.show_list(title, users, USER_COLUMNS, self.user_row)

    def user_row(self, user):
        """Retourne les cellules du collaborateur, dans l'ordre de USER_COLUMNS."""
        return (user.id, user.name, user.email, user.group.name)

    def ask_new_user(self, groups, validators):
        """Demande les informations d'un nouveau collaborateur et les retourne."""
        self.show_title("Création d'un collaborateur")
        name = self.ask_until_valid("Nom complet : ", validators["name"])
        email = self.ask_until_valid("Email : ", validators["email"])
        group = self.ask_choice("Département", groups)
        password = self.ask_password(validators["password"])
        return {"name": name, "email": email, "password": password, "group": group}

    def ask_user_changes(self, user, groups, validators):
        """Demande les nouvelles valeurs d'un collaborateur (Entrée seule garde la
        valeur actuelle) et les retourne ; `password` vaut None s'il ne change pas."""
        self.show_title(f"Modification de « {user.name} »")
        self.show_message("Entrée seule garde la valeur actuelle.", style="dim")
        name = self.ask_optional("Nom complet", user.name, validators["name"])
        email = self.ask_optional("Email", user.email, validators["email"])
        group = self.ask_choice("Département", groups, current=user.group)
        password = None
        if self.ask_confirmation("Changer le mot de passe ?"):
            password = self.ask_password(validators["password"])
        return {"name": name, "email": email, "group": group, "password": password}

    def ask_password(self, validate):
        """Demande le mot de passe (sans l'afficher) jusqu'à ce qu'il soit valide et
        confirmé à l'identique."""
        is_valid = False
        while not is_valid:
            password = getpass("Mot de passe : ")
            try:
                validate(password)
            except ValidationError as error:
                self.show_error(error)
                continue
            if password == getpass("Confirmer le mot de passe : "):
                is_valid = True
            else:
                self.show_error("les mots de passe ne correspondent pas.")
        return password

    def ask_email(self):
        """Demande l'email du collaborateur à modifier ou supprimer."""
        return input("Email du collaborateur : ").strip()

    def show_user_created(self, user):
        self.show_success(
            f"Collaborateur « {user.name} » créé (pole : {user.group.name})."
        )

    def show_user_updated(self, user):
        self.show_success(
            f"Collaborateur « {user.name} » modifié (pole : {user.group.name})."
        )

    def show_user_deleted(self, name):
        self.show_success(f"Collaborateur « {name} » supprimé.")

    def login(self):
        """Demande l'email et le mot de passe (sans l'afficher) et les retourne."""
        self.show_title("Connexion")
        email = input("Email : ").strip()
        password = getpass("Mot de passe : ")
        return email, password

    def ask_change_account(self, user):
        """Signale la session déjà ouverte et demande s'il faut changer de compte."""
        self.show_message(
            f"Vous êtes déjà connecté : {user.name} (pole : {user.group.name}).",
            style="yellow",
        )
        return self.ask_confirmation("Se connecter avec un autre compte ?")

    def show_logged_in(self, user):
        self.show_success(f"Bienvenue {user.name} (pole : {user.group.name}).")

    def show_logged_out(self):
        self.show_success("Vous êtes déconnecté.")
