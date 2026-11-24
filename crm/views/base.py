"""Classe mère des vues : la saisie et l'affichage communs à tous les écrans."""

from crm.exceptions import ValidationError

DATE_FORMAT = "%d/%m/%Y %H:%M"


class View:
    """Saisie et affichage partagés par toutes les vues."""

    def show_error(self, message):
        print(f"Erreur : {message}")

    def show_title(self, title):
        print(f"\n=== {title} ===")

    def show_list(self, title, items, format_item):
        """Affiche le titre puis une ligne par élément, mise en forme par
        `format_item` (ou « Aucun résultat. » si la liste est vide)."""
        self.show_title(title)
        if not items:
            print("Aucun résultat.")
        for item in items:
            print(format_item(item))

    def ask_until_valid(self, prompt, validate, *args):
        """Redemande la saisie tant que `validate` la refuse, puis retourne la
        valeur vérifiée (et convertie) par `validate`."""
        is_valid = False
        while not is_valid:
            try:
                result = validate(input(prompt).strip(), *args)
                is_valid = True
            except ValidationError as error:
                self.show_error(error)
        return result

    def ask_optional(self, label, current, validate, *args, shown=None):
        """Comme ask_until_valid, mais Entrée seule retourne la valeur actuelle
        (affichée telle quelle, ou sous la forme `shown` si elle est fournie)."""
        shown = current if shown is None else shown
        is_valid = False
        while not is_valid:
            value = input(f"{label} [{shown}] : ").strip()
            if not value:
                result = current
                is_valid = True
            else:
                try:
                    result = validate(value, *args)
                    is_valid = True
                except ValidationError as error:
                    self.show_error(error)
        return result

    def ask_choice(self, label, items, current=None):
        """Affiche `items` numérotés (par leur nom) et retourne celui choisi
        (Entrée seule garde `current` s'il est fourni)."""
        for number, item in enumerate(items, start=1):
            print(f"  {number}. {item.name}")
        prompt = f"{label} (numéro)"
        if current:
            prompt += f" [{current.name}]"
        is_valid = False
        while not is_valid:
            choice = input(f"{prompt} : ").strip()
            if current and not choice:
                result = current
                is_valid = True
            elif choice.isdecimal() and 1 <= int(choice) <= len(items):
                result = items[int(choice) - 1]
                is_valid = True
            else:
                self.show_error(f"entrez un numéro entre 1 et {len(items)}.")
        return result

    def ask_confirmation(self, question, default=False):
        """Pose une question oui/non ; seul « Y » (ou « y ») vaut oui, Entrée seule
        retourne `default`."""
        answer = input(f"{question} (Y/N) : ").strip().lower()
        if not answer:
            return default
        return answer == "y"

    def ask_id(self, label):
        """Demande le numéro d'un élément (affiché « #12 » dans les listes)."""
        return input(f"N° {label} : ").strip().lstrip("#")
