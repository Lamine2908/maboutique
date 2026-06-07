"""
urls.py — URLs racine du projet.
Agrège les routes de l'app boutique + admin + auth.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # Routes d'authentification (login/logout)
    path('auth/', include('boutique.auth_urls')),
    # Routes principales de l'application boutique
    path('', include('boutique.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
