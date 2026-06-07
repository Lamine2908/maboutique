#!/usr/bin/env python
"""
manage.py — Utilitaire Django pour les commandes de gestion.
Usage : python manage.py runserver / migrate / createsuperuser
"""
import os
import sys

def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django introuvable. Installez les dépendances : pip install -r requirements.txt"
        ) from exc
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()
