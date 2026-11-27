from rich.console import Console
from rich.table import Table
from rich.text import Text

from crm.exceptions import ValidationError

DATE_FORMAT = "%d/%m/%Y %H:%M"
DAY_FORMAT = "%d/%m/%Y"


class View:
    """Saisie et affichage partagés par toutes les vues."""

    console = Console()

    def show_message(self, message, style=None):
        self.console.print(message, style=style, markup=False, highlight=False)

    def show_success(self, message):
        self.show_message(message, style="bold green")

    def show_error(self, message):
        self.show_message(f"Erreur : {message}", style="bold red")

    def show_title(self, title):
        self.console.print()
        self.console.rule(Text(title, style="bold cyan"))

    def show_list(self, title, items, columns, to_row):
        """Affiche `items` dans un tableau : une colonne par nom de `columns`, une
        ligne par élément, dont les cellules sont données par `to_row` (ou
        « Aucun résultat. » si la liste est vide)."""
        if not items:
            self.show_title(title)
            self.show_message("Aucun résultat.", style="yellow")
            return
        table = Table(title=Text(title, style="bold cyan"), header_style="bold")
        for column in columns:
            table.add_column(column)
        for item in items:
            table.add_row(*[self.cell(value) for value in to_row(item)])
        self.console.print()
        self.console.print(table)

    def cell(self, value):
        """Retourne `value` en texte brut pour le tableau (un `Text` déjà mis en
        forme est gardé tel quel)."""
        return value if isinstance(value, Text) else Text(str(value))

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
            self.show_message(f"  {number}. {item.name}")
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
        """Demande le numéro d'un élément (affiché dans la colonne « N° »)."""
        return input(f"N° {label} : ").strip().lstrip("#")
