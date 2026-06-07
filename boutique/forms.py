"""
forms.py — Formulaires Django pour toutes les entités de la boutique.
Validation côté serveur, messages d'erreur en français.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Produit, Categorie, Vente, LigneVente, MouvementStock


class LoginForm(AuthenticationForm):
    """Formulaire de connexion personnalisé avec style Bootstrap."""
    username = forms.CharField(
        label='Nom d\'utilisateur',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Identifiant'})
    )
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Mot de passe'})
    )


class CategorieForm(forms.ModelForm):
    """Formulaire de création/édition d'une catégorie."""
    class Meta:
        model = Categorie
        fields = ['nom', 'description']
        labels = {'nom': 'Nom de la catégorie', 'description': 'Description'}
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ProduitForm(forms.ModelForm):
    """
    Formulaire complet de gestion des produits.
    Validation : prix_vente >= prix_achat, quantité >= 0.
    """
    class Meta:
        model = Produit
        fields = ['nom', 'description', 'categorie', 'prix_achat', 'prix_vente',
                  'quantite_stock', 'seuil_alerte', 'image', 'actif']
        labels = {
            'nom': 'Nom du produit',
            'description': 'Description',
            'categorie': 'Catégorie',
            'prix_achat': 'Prix d\'achat (FCFA)',
            'prix_vente': 'Prix de vente (FCFA)',
            'quantite_stock': 'Quantité en stock',
            'seuil_alerte': 'Seuil d\'alerte stock',
            'image': 'Image du produit',
            'actif': 'Produit actif',
        }
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
            'prix_achat': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'prix_vente': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'quantite_stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'seuil_alerte': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        prix_achat = cleaned_data.get('prix_achat')
        prix_vente = cleaned_data.get('prix_vente')
        if prix_achat and prix_vente and prix_vente < prix_achat:
            raise forms.ValidationError("Le prix de vente ne peut pas être inférieur au prix d'achat.")
        return cleaned_data


class VenteForm(forms.ModelForm):
    """En-tête de vente : client, note."""
    class Meta:
        model = Vente
        fields = ['client', 'note', 'telephone']
        labels = {'client': 'Nom du client (optionnel)', 'note': 'Note / Observation', 'telephone': 'Téléphone (optionnel)'}
        widgets = {
            'client': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Client anonyme'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'telephone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Numéro de téléphone'}),
        }


class LigneVenteForm(forms.ModelForm):
    """
    Formulaire pour une ligne de vente (produit + quantité).
    Vérifie que le stock est suffisant avant de valider.
    """
    class Meta:
        model = LigneVente
        fields = ['produit', 'quantite']
        labels = {'produit': 'Produit', 'quantite': 'Quantité'}
        widgets = {
            'produit': forms.Select(attrs={'class': 'form-select produit-select'}),
            'quantite': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        produit = cleaned_data.get('produit')
        quantite = cleaned_data.get('quantite')
        if produit and quantite:
            if quantite <= 0:
                raise forms.ValidationError("La quantité doit être supérieure à 0.")
            if produit.quantite_stock < quantite:
                raise forms.ValidationError(
                    f"Stock insuffisant pour '{produit.nom}'. "
                    f"Disponible : {produit.quantite_stock}, demandé : {quantite}."
                )
        return cleaned_data


# FormSet dynamique pour les lignes de vente (plusieurs produits par vente)
LigneVenteFormSet = forms.inlineformset_factory(
    Vente, LigneVente,
    form=LigneVenteForm,
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class MouvementStockForm(forms.Form):
    """Formulaire manuel d'entrée/ajustement de stock."""
    TYPE_CHOICES = [
        ('ENTREE', 'Entrée de stock'),
        ('AJUSTEMENT', 'Ajustement manuel'),
    ]
    produit = forms.ModelChoiceField(
    queryset=Produit.objects.filter(actif=True).order_by('nom'),
    label='Produit',
    empty_label='— Sélectionnez un produit —',
    widget=forms.Select(attrs={'class': 'form-select'})
    )

    type_mouvement = forms.ChoiceField(
        choices=TYPE_CHOICES,
        label='Type de mouvement',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    quantite = forms.IntegerField(
        label='Quantité',
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    note = forms.CharField(
        label='Note / Raison',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )


class FiltreVenteForm(forms.Form):
    """Formulaire de filtrage des ventes par date et client."""
    date_debut = forms.DateField(
        required=False,
        label='Du',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_fin = forms.DateField(
        required=False,
        label='Au',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    client = forms.CharField(
        required=False,
        label='Client',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du client'})
    )
