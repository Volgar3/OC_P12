"""Classe mère des managers : l'accès à la base commun à tous."""


class Manager:
    """Garde la session SQLAlchemy utilisée pour lire et écrire en base.

    Chaque manager enfant indique dans `model` la table qu'il gère."""

    model = None

    def __init__(self, session):
        self.session = session

    def get_by_id(self, item_id):
        """Retourne l'élément ayant cet id, ou None."""
        return self.session.get(self.model, item_id)
