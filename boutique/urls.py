"""
urls.py — Routes de l'application boutique.
Organisation : Dashboard, Produits, Catégories, Stock, Ventes, Factures, Stats, Audit.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Produits
    path('produits/', views.produit_liste, name='produit_liste'),
    path('produits/nouveau/', views.produit_creer, name='produit_creer'),
    path('produits/<int:pk>/', views.produit_detail, name='produit_detail'),
    path('produits/<int:pk>/modifier/', views.produit_modifier, name='produit_modifier'),
    path('produits/<int:pk>/supprimer/', views.produit_supprimer, name='produit_supprimer'),

    # Catégories
    path('categories/', views.categorie_liste, name='categorie_liste'),

    # Stock
    path('stock/', views.stock_liste, name='stock_liste'),
    path('stock/entree/', views.stock_entree, name='stock_entree'),

    # Ventes
    path('ventes/', views.vente_liste, name='vente_liste'),
    path('ventes/nouvelle/', views.vente_creer, name='vente_creer'),
    path('ventes/<int:pk>/', views.vente_detail, name='vente_detail'),
    path('ventes/<int:pk>/annuler/', views.vente_annuler, name='vente_annuler'),

    # Factures
    path('factures/', views.facture_liste, name='facture_liste'),
    path('factures/<int:pk>/pdf/', views.facture_telecharger, name='facture_telecharger'),

    # Statistiques
    path('statistiques/', views.statistiques, name='statistiques'),

    # Audit
    path('audit/', views.audit_liste, name='audit_liste'),
]
