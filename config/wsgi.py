"""
wsgi.py — Point d'entrée WSGI pour gunicorn (production).
Utilisé par le Procfile : gunicorn config.wsgi
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
application = get_wsgi_application()
