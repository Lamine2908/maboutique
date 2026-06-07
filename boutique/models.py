"""
models.py — Définition de tous les modèles de la boutique.
Modules : Produit, Catégorie, MouvementStock, Vente, LigneVente, Facture, JournalAudit.
"""

import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from phonenumber_field.modelfields import PhoneNumberField
from django.core.validators import RegexValidator


class Categorie(models.Model):
    """Catégorie de produit (ex : Électronique, Vêtements, Alimentation…)."""
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Catégorie"
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Produit(models.Model):
    """
    Modèle principal des produits vendus en boutique.
    Gère le stock, les prix, les alertes de réapprovisionnement.
    """
    # Identifiant unique auto-généré (format : PRD-XXXX)
    code_produit = models.CharField(max_length=20, unique=True, blank=True)
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, null=True, blank=True, related_name='produits')
    prix_achat = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    prix_vente = models.DecimalField(max_digits=10, decimal_places=2)
    quantite_stock = models.IntegerField(default=0)
    unite = models.CharField(max_length=15, null=True)
    # Seuil en dessous duquel une alerte stock faible est déclenchée
    seuil_alerte = models.IntegerField(default=5)
    image = models.ImageField(upload_to='produits/', blank=True, null=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Produit"
        ordering = ['nom']

    def save(self, *args, **kwargs):
        """Génère automatiquement un code produit unique à la création."""
        if not self.code_produit:
            # Format PRD-XXXX avec un court UUID hexadécimal
            self.code_produit = f"PRD-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    @property
    def stock_faible(self):
        """Retourne True si le stock est en dessous du seuil d'alerte."""
        return self.quantite_stock <= self.seuil_alerte

    @property
    def marge(self):
        """Calcule la marge brute unitaire."""
        return self.prix_vente - self.prix_achat

    def __str__(self):
        return f"{self.code_produit} — {self.nom}"

class MouvementStock(models.Model):
    """
    Historique de tous les mouvements de stock (entrées et sorties).
    Utilisé pour l'audit de traçabilité.
    """
    TYPE_CHOICES = [
        ('ENTREE', 'Entrée de stock'),
        ('SORTIE', 'Sortie de stock'),
        ('AJUSTEMENT', 'Ajustement manuel'),
        ('ANNULATION', 'Annulation de vente'),
    ]

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='mouvements')
    type_mouvement = models.CharField(max_length=20, choices=TYPE_CHOICES)
    quantite = models.IntegerField()  # Positif pour entrée, négatif pour sortie
    unite = models.CharField(max_length=15, null=True)
    stock_avant = models.IntegerField()  # Stock avant le mouvement
    stock_apres = models.IntegerField()  # Stock après le mouvement
    note = models.TextField(blank=True)
    # Utilisateur responsable du mouvement
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='mouvements_stock')
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mouvement de stock"
        ordering = ['-date']

    def __str__(self):
        return f"{self.type_mouvement} — {self.produit.nom} ({self.quantite}) le {self.date.strftime('%d/%m/%Y')}"


class Vente(models.Model):
    """
    En-tête de vente. Contient les infos globales d'une transaction.
    Les détails produits sont dans LigneVente.
    """
    STATUT_CHOICES = [
        ('EN_COURS', 'En cours'),
        ('VALIDEE', 'Validée'),
        ('ANNULEE', 'Annulée'),
    ]

    # Numéro de vente auto-incrémenté
    numero_vente = models.CharField(max_length=20, unique=True, blank=True)
    client = models.CharField(max_length=200, blank=True, default='anonyme')
    telephone = PhoneNumberField(null=True, blank=True)
    adresse = models.CharField(max_length=100, blank=True, default='TOUBA')
    vendeur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='ventes')
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='VALIDEE')
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    note = models.TextField(blank=True)
    date = models.DateTimeField(default=timezone.now)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Vente"
        ordering = ['-date']

    def save(self, *args, **kwargs):
        """Génère automatiquement un numéro de vente unique."""
        if not self.numero_vente:
            derniere = Vente.objects.order_by('-id').first()
            num = (derniere.id + 1) if derniere else 1
            self.numero_vente = f"VNT-{num:06d}"
        super().save(*args, **kwargs)

    def calculer_total(self):
        """Recalcule et sauvegarde le total à partir des lignes de vente."""
        self.total = sum(ligne.sous_total for ligne in self.lignes.all())
        self.save(update_fields=['total'])

    def __str__(self):
        return f"{self.numero_vente} — {self.client} ({self.date.strftime('%d/%m/%Y')})"


class LigneVente(models.Model):
    """
    Ligne détaillée d'une vente (un produit, une quantité, un prix).
    Relation N:1 avec Vente.
    """
    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='lignes')
    produit = models.ForeignKey(Produit, on_delete=models.PROTECT, related_name='lignes_vente')
    quantite = models.IntegerField()
    unite = models.CharField(max_length=15, null=True)
    # Prix au moment de la vente (figé pour l'historique)
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def sous_total(self):
        return self.quantite * self.prix_unitaire

    def __str__(self):
        return f"{self.produit.nom} x{self.quantite} @ {self.prix_unitaire}"


class Facture(models.Model):
    """
    Facture générée automatiquement après chaque vente validée.
    Non supprimable pour conformité comptable/audit.
    Le PDF est généré via ReportLab et stocké.
    """
    vente = models.OneToOneField(Vente, on_delete=models.PROTECT, related_name='facture')
    numero_facture = models.CharField(max_length=20, unique=True, blank=True)
    fichier_pdf = models.FileField(upload_to='factures/', blank=True)
    date_emission = models.DateTimeField(auto_now_add=True)
    # Copie du total au moment de l'émission (immuable)
    montant = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Facture"
        ordering = ['-date_emission']

    def save(self, *args, **kwargs):
        """Génère automatiquement un numéro de facture séquentiel."""
        if not self.numero_facture:
            derniere = Facture.objects.order_by('-id').first()
            num = (derniere.id + 1) if derniere else 1
            annee = timezone.now().year
            self.numero_facture = f"FAC-{annee}-{num:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.numero_facture} — {self.montant} FCFA"


class JournalAudit(models.Model):
    """
    Journal d'audit immuable. Enregistre toutes les actions sensibles.
    Connexions, CRUD produits/ventes, modifications stock, etc.
    Ne doit jamais être modifié ou supprimé.
    """
    ACTION_CHOICES = [
        ('CONNEXION', 'Connexion'),
        ('DECONNEXION', 'Déconnexion'),
        ('CREATION_PRODUIT', 'Création produit'),
        ('MODIFICATION_PRODUIT', 'Modification produit'),
        ('SUPPRESSION_PRODUIT', 'Suppression produit'),
        ('CREATION_VENTE', 'Création vente'),
        ('ANNULATION_VENTE', 'Annulation vente'),
        ('ENTREE_STOCK', 'Entrée de stock'),
        ('AJUSTEMENT_STOCK', 'Ajustement de stock'),
        ('CREATION_CATEGORIE', 'Création catégorie'),
        ('AUTRE', 'Autre action'),
    ]

    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    detail = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Journal d'audit"
        ordering = ['-date']

    def __str__(self):
        user = self.utilisateur.username if self.utilisateur else 'Inconnu'
        return f"[{self.date.strftime('%d/%m/%Y %H:%M')}] {user} — {self.get_action_display()}"


