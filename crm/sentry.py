"""Journalisation avec Sentry : exceptions inattendues et événements métier.

Le DSN est lu dans la variable d'environnement SENTRY_DSN (fichier .env, jamais
versionné). S'il est vide, Sentry reste désactivé et l'application fonctionne
normalement."""

import os

import sentry_sdk


def init_sentry():
    """Démarre Sentry si SENTRY_DSN est renseigné ; retourne True s'il est actif."""
    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=os.getenv("SENTRY_ENVIRONMENT", "development"),
        # Aucune donnée personnelle : ni identité, ni variables locales (un mot de
        # passe en cours de saisie), ni paramètres des requêtes SQL (des emails).
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "database_query_data": False,
        },
    )
    return True


def is_active():
    """Retourne True si Sentry a été démarré."""
    return sentry_sdk.is_initialized()


def log_event(message, **details):
    """Envoie un événement métier (niveau info) avec ses `details` (des
    identifiants, jamais de mot de passe)."""
    sentry_sdk.capture_message(message, level="info", contexts={"details": details})


def log_exception(error):
    """Envoie une exception inattendue, avec sa trace."""
    sentry_sdk.capture_exception(error)
