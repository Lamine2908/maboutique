"""
admin.py — Configuration de l'interface Django Admin.
Expose tous les modèles avec des vues enrichies pour la gestion avancée.
"""

from django.contrib import admin
from .models import Produit, Categorie, MouvementStock, Vente, LigneVente, Facture, JournalAudit


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ['nom', 'description', 'date_creation']
    search_fields = ['nom']


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ['code_produit', 'nom', 'categorie', 'prix_vente', 'quantite_stock', 'stock_faible', 'actif']
    list_filter = ['categorie', 'actif']
    search_fields = ['nom', 'code_produit']
    readonly_fields = ['code_produit', 'date_creation', 'date_modification']
    list_per_page = 30


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = ['date', 'produit', 'type_mouvement', 'quantite', 'stock_avant', 'stock_apres', 'utilisateur']
    list_filter = ['type_mouvement', 'date']
    readonly_fields = ['date']
    date_hierarchy = 'date'


class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0
    readonly_fields = ['sous_total']


@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ['numero_vente', 'client', 'vendeur', 'total', 'statut', 'date']
    list_filter = ['statut', 'date']
    readonly_fields = ['numero_vente', 'date_creation']
    inlines = [LigneVenteInline]
    date_hierarchy = 'date'


@admin.register(Facture)
class FactureAdmin(admin.ModelAdmin):
    list_display = ['numero_facture', 'vente', 'montant', 'date_emission']
    readonly_fields = ['numero_facture', 'date_emission', 'montant']  # Immuable pour audit
    list_per_page = 50

    def has_delete_permission(self, request, obj=None):
        """Interdit la suppression des factures pour conformité."""
        return False


@admin.register(JournalAudit)
class JournalAuditAdmin(admin.ModelAdmin):
    list_display = ['date', 'utilisateur', 'action', 'ip_address']
    list_filter = ['action', 'date']
    readonly_fields = ['date', 'utilisateur', 'action', 'detail', 'ip_address']
    date_hierarchy = 'date'

    def has_add_permission(self, request):
        return False  # Le journal ne peut être créé qu'automatiquement

    def has_delete_permission(self, request, obj=None):
        return False  # Immuable

    def has_change_permission(self, request, obj=None):
        return False  # Lecture seule
