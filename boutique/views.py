"""
views.py — Vues de toute l'application boutique.
Organisé par module : Dashboard, Produits, Stock, Ventes, Factures, Audit.
Toutes les vues nécessitent une authentification (login_required).
"""

import csv
import json
from datetime import date, timedelta
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, logout
from django.contrib import messages
from django.http import HttpResponse, FileResponse
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.core.files.base import ContentFile

from .models import (
    Produit, Categorie, Vente, LigneVente, MouvementStock,
    Facture, JournalAudit
)
from .forms import (
    ProduitForm, CategorieForm, VenteForm, LigneVenteFormSet,
    MouvementStockForm, FiltreVenteForm, LoginForm
)
from .pdf_facture import generer_facture_pdf


# ─────────────────────────── UTILITAIRES ────────────────────────────

def est_admin(user):
    """Vérifie si l'utilisateur est superutilisateur (Administrateur)."""
    return user.is_superuser or user.is_staff


def journaliser(utilisateur, action, detail='', request=None):
    """Enregistre une entrée dans le journal d'audit."""
    ip = None
    if request:
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR'))
    JournalAudit.objects.create(
        utilisateur=utilisateur,
        action=action,
        detail=detail,
        ip_address=ip
    )


# ─────────────────────────── AUTHENTIFICATION ────────────────────────

def login_view(request):
    """Vue de connexion. Journalise la connexion réussie."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        journaliser(user, 'CONNEXION', f'Connexion depuis {request.META.get("REMOTE_ADDR")}', request)
        messages.success(request, f'Bienvenue, {user.get_full_name() or user.username} !')
        return redirect('dashboard')
    return render(request, 'registration/login.html', {'form': form})


def logout_view(request):
    """Déconnexion avec journalisation."""
    if request.user.is_authenticated:
        journaliser(request.user, 'DECONNEXION', '', request)
    logout(request)
    messages.info(request, 'Vous avez été déconnecté.')
    return redirect('login')


# ─────────────────────────── DASHBOARD ───────────────────────────────

@login_required
def dashboard(request):
    """
    Tableau de bord principal avec statistiques et graphiques.
    Données : ventes du jour, du mois, produits en alerte, top produits.
    """
    today = date.today()
    debut_mois = today.replace(day=1)
    debut_semaine = today - timedelta(days=6)

    # Statistiques générales
    ventes_jour = Vente.objects.filter(
        date__date=today, statut='VALIDEE'
    ).aggregate(total=Sum('total'), count=Count('id'))

    ventes_mois = Vente.objects.filter(
        date__date__gte=debut_mois, statut='VALIDEE'
    ).aggregate(total=Sum('total'), count=Count('id'))

    nb_produits = Produit.objects.filter(actif=True).count()
    produits_alerte = Produit.objects.filter(
        actif=True, quantite_stock__lte=models_seuil()
    ).count()
    # Requête directe pour éviter la propriété Python (non compatible ORM)
    from django.db.models import F
    produits_alerte = Produit.objects.filter(
        actif=True, quantite_stock__lte=F('seuil_alerte')
    ).count()

    # Top 5 produits les plus vendus (dernier mois)
    top_produits = (
        LigneVente.objects
        .filter(vente__date__date__gte=debut_mois, vente__statut='VALIDEE')
        .values('produit__nom')
        .annotate(total_vendu=Sum('quantite'), chiffre=Sum('sous_total' if False else 'quantite'))
        .order_by('-total_vendu')[:5]
    )

    # Graphique : ventes des 7 derniers jours
    labels_7j = []
    data_7j = []
    for i in range(6, -1, -1):
        jour = today - timedelta(days=i)
        total = Vente.objects.filter(
            date__date=jour, statut='VALIDEE'
        ).aggregate(t=Sum('total'))['t'] or 0
        labels_7j.append(jour.strftime('%d/%m'))
        data_7j.append(float(total))

    # Produits en alerte stock
    alertes = Produit.objects.filter(
        actif=True, quantite_stock__lte=F('seuil_alerte')
    ).order_by('quantite_stock')[:10]

    context = {
        'ventes_jour_total': ventes_jour['total'] or 0,
        'ventes_jour_count': ventes_jour['count'] or 0,
        'ventes_mois_total': ventes_mois['total'] or 0,
        'ventes_mois_count': ventes_mois['count'] or 0,
        'nb_produits': nb_produits,
        'produits_alerte': produits_alerte,
        'alertes': alertes,
        'labels_7j': json.dumps(labels_7j),
        'data_7j': json.dumps(data_7j),
    }
    return render(request, 'boutique/dashboard.html', context)


def models_seuil():
    """Helper temporaire pour éviter une erreur de référence circulaire."""
    return 0


# ─────────────────────────── PRODUITS ────────────────────────────────

@login_required
def produit_liste(request):
    """Liste des produits avec recherche et filtrage par catégorie."""
    qs = Produit.objects.select_related('categorie').filter(actif=True)
    q = request.GET.get('q', '')
    categorie_id = request.GET.get('categorie', '')
    alerte = request.GET.get('alerte', '')

    if q:
        qs = qs.filter(Q(nom__icontains=q) | Q(code_produit__icontains=q))
    if categorie_id:
        qs = qs.filter(categorie_id=categorie_id)

    from django.db.models import F
    if alerte:
        qs = qs.filter(quantite_stock__lte=F('seuil_alerte'))

    categories = Categorie.objects.all()
    context = {
        'produits': qs,
        'categories': categories,
        'q': q,
        'categorie_id': categorie_id,
        'alerte': alerte,
    }
    return render(request, 'boutique/produit_liste.html', context)


@login_required
def produit_detail(request, pk):
    """Détail d'un produit avec historique des mouvements de stock."""
    produit = get_object_or_404(Produit, pk=pk)
    mouvements = produit.mouvements.all()[:20]
    return render(request, 'boutique/produit_detail.html', {
        'produit': produit,
        'mouvements': mouvements
    })


@login_required
def produit_creer(request):
    """Création d'un nouveau produit avec journalisation."""
    form = ProduitForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        produit = form.save()
        journaliser(request.user, 'CREATION_PRODUIT', f'Produit créé : {produit.nom} ({produit.code_produit})', request)
        messages.success(request, f'Produit "{produit.nom}" créé avec succès.')
        return redirect('produit_liste')
    return render(request, 'boutique/produit_form.html', {'form': form, 'titre': 'Nouveau produit'})


@login_required
def produit_modifier(request, pk):
    """Modification d'un produit existant avec journalisation."""
    produit = get_object_or_404(Produit, pk=pk)
    form = ProduitForm(request.POST or None, request.FILES or None, instance=produit)
    if form.is_valid():
        form.save()
        journaliser(request.user, 'MODIFICATION_PRODUIT', f'Produit modifié : {produit.nom}', request)
        messages.success(request, f'Produit "{produit.nom}" mis à jour.')
        return redirect('produit_detail', pk=pk)
    return render(request, 'boutique/produit_form.html', {'form': form, 'titre': f'Modifier {produit.nom}', 'produit': produit})


@login_required
@user_passes_test(est_admin)
def produit_supprimer(request, pk):
    """Suppression logique d'un produit (actif=False). Réservée aux admins."""
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        nom = produit.nom
        produit.actif = False
        produit.save()
        journaliser(request.user, 'SUPPRESSION_PRODUIT', f'Produit désactivé : {nom}', request)
        messages.warning(request, f'Produit "{nom}" désactivé.')
        return redirect('produit_liste')
    return render(request, 'boutique/confirmer_suppression.html', {'objet': produit, 'type': 'produit'})


# ─────────────────────────── CATÉGORIES ──────────────────────────────

@login_required
def categorie_liste(request):
    categories = Categorie.objects.annotate(nb_produits=Count('produits'))
    form = CategorieForm()
    if request.method == 'POST':
        form = CategorieForm(request.POST)
        if form.is_valid():
            cat = form.save()
            journaliser(request.user, 'CREATION_CATEGORIE', f'Catégorie : {cat.nom}', request)
            messages.success(request, f'Catégorie "{cat.nom}" créée.')
            return redirect('categorie_liste')
    return render(request, 'boutique/categorie_liste.html', {'categories': categories, 'form': form})


# ─────────────────────────── STOCK ───────────────────────────────────

@login_required
def stock_liste(request):
    """Liste des mouvements de stock avec export CSV."""
    mouvements = MouvementStock.objects.select_related('produit', 'utilisateur').all()[:200]

    if request.GET.get('export') == 'csv':
        return _export_stock_csv(mouvements)

    return render(request, 'boutique/stock_liste.html', {'mouvements': mouvements})


@login_required
def stock_entree(request):
    """Formulaire d'entrée manuelle de stock."""
    form = MouvementStockForm(request.POST or None)
    if form.is_valid():
        produit = form.cleaned_data['produit']
        quantite = form.cleaned_data['quantite']
        type_mv = form.cleaned_data['type_mouvement']
        note = form.cleaned_data['note']

        stock_avant = produit.quantite_stock
        if type_mv == 'ENTREE':
            produit.quantite_stock += quantite
        elif type_mv == 'AJUSTEMENT':
            produit.quantite_stock = quantite  # Remplacement direct
        produit.save()

        MouvementStock.objects.create(
            produit=produit,
            type_mouvement=type_mv,
            quantite=quantite,
            stock_avant=stock_avant,
            stock_apres=produit.quantite_stock,
            note=note,
            utilisateur=request.user
        )
        journaliser(request.user, 'ENTREE_STOCK',
                    f'{type_mv} de {quantite} pour {produit.nom}. Stock: {stock_avant}→{produit.quantite_stock}', request)
        messages.success(request, 'Mouvement de stock enregistré.')
        return redirect('stock_liste')

    return render(request, 'boutique/stock_entree.html', {'form': form})


def _export_stock_csv(mouvements):
    """Génère un fichier CSV des mouvements de stock."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="mouvements_stock.csv"'
    response.write('\ufeff')  # BOM UTF-8 pour Excel
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Date', 'Produit', 'Type', 'Quantité', 'Stock avant', 'Stock après', 'Utilisateur', 'Note'])
    for mv in mouvements:
        writer.writerow([
            mv.date.strftime('%d/%m/%Y %H:%M'),
            mv.produit.nom,
            mv.get_type_mouvement_display(),
            mv.quantite,
            mv.stock_avant,
            mv.stock_apres,
            mv.utilisateur.username if mv.utilisateur else '-',
            mv.note,
        ])
    return response


# ─────────────────────────── VENTES ──────────────────────────────────

@login_required
def vente_liste(request):
    """Liste des ventes avec filtres date/client."""
    form = FiltreVenteForm(request.GET or None)
    qs = Vente.objects.select_related('vendeur').prefetch_related('lignes').all()

    if form.is_valid():
        if form.cleaned_data.get('date_debut'):
            qs = qs.filter(date__date__gte=form.cleaned_data['date_debut'])
        if form.cleaned_data.get('date_fin'):
            qs = qs.filter(date__date__lte=form.cleaned_data['date_fin'])
        if form.cleaned_data.get('client'):
            qs = qs.filter(client__icontains=form.cleaned_data['client'])

    total_global = qs.filter(statut='VALIDEE').aggregate(t=Sum('total'))['t'] or 0

    return render(request, 'boutique/vente_liste.html', {
        'ventes': qs[:100],
        'form': form,
        'total_global': total_global,
    })


@login_required
def vente_creer(request):
    """
    Création d'une vente avec ses lignes (FormSet).
    Déstocke automatiquement les produits et génère la facture PDF.
    """
    vente_form = VenteForm(request.POST or None)
    formset = LigneVenteFormSet(request.POST or None)

    if request.method == 'POST' and vente_form.is_valid() and formset.is_valid():
        # Création de la vente
        vente = vente_form.save(commit=False)
        vente.vendeur = request.user
        vente.statut = 'VALIDEE'
        vente.save()

        # Enregistrement des lignes + déstock automatique
        total = Decimal('0')
        for ligne_form in formset:
            if ligne_form.cleaned_data and not ligne_form.cleaned_data.get('DELETE'):
                ligne = ligne_form.save(commit=False)
                ligne.vente = vente
                ligne.prix_unitaire = ligne.produit.prix_vente
                ligne.save()

                # Mise à jour du stock
                produit = ligne.produit
                stock_avant = produit.quantite_stock
                produit.quantite_stock -= ligne.quantite
                produit.save()

                MouvementStock.objects.create(
                    produit=produit,
                    type_mouvement='SORTIE',
                    quantite=ligne.quantite,
                    stock_avant=stock_avant,
                    stock_apres=produit.quantite_stock,
                    note=f'Vente {vente.numero_vente}',
                    utilisateur=request.user
                )
                total += ligne.sous_total

        # Mise à jour du total
        vente.total = total
        vente.save()

        # Génération automatique de la facture
        facture = Facture.objects.create(vente=vente, montant=total)
        pdf_bytes = generer_facture_pdf(facture)
        nom_fichier = f"{facture.numero_facture}.pdf"
        facture.fichier_pdf.save(nom_fichier, ContentFile(pdf_bytes), save=True)

        journaliser(request.user, 'CREATION_VENTE',
                    f'Vente {vente.numero_vente} — {total} FCFA — Client: {vente.client}', request)
        messages.success(request, f'Vente {vente.numero_vente} créée. Facture {facture.numero_facture} générée.')
        return redirect('vente_detail', pk=vente.pk)

    return render(request, 'boutique/vente_form.html', {
        'vente_form': vente_form,
        'formset': formset,
        'produits_json': _produits_json(),
    })


def _produits_json():
    """Retourne la liste des produits en JSON pour l'autocomplétion."""
    produits = Produit.objects.filter(actif=True, quantite_stock__gt=0).values(
        'id', 'nom', 'code_produit', 'prix_vente', 'quantite_stock'
    )
    return json.dumps(list(produits), default=str)


@login_required
def vente_detail(request, pk):
    """Détail complet d'une vente."""
    vente = get_object_or_404(Vente, pk=pk)
    return render(request, 'boutique/vente_detail.html', {'vente': vente})


@login_required
@user_passes_test(est_admin)
def vente_annuler(request, pk):
    """
    Annulation d'une vente. Remet le stock à jour.
    Réservée aux admins. La facture est conservée pour audit.
    """
    vente = get_object_or_404(Vente, pk=pk, statut='VALIDEE')
    if request.method == 'POST':
        for ligne in vente.lignes.all():
            produit = ligne.produit
            stock_avant = produit.quantite_stock
            produit.quantite_stock += ligne.quantite
            produit.save()
            MouvementStock.objects.create(
                produit=produit,
                type_mouvement='ANNULATION',
                quantite=ligne.quantite,
                stock_avant=stock_avant,
                stock_apres=produit.quantite_stock,
                note=f'Annulation vente {vente.numero_vente}',
                utilisateur=request.user
            )
        vente.statut = 'ANNULEE'
        vente.save()
        journaliser(request.user, 'ANNULATION_VENTE', f'Vente annulée : {vente.numero_vente}', request)
        messages.warning(request, f'Vente {vente.numero_vente} annulée. Stock rétabli.')
        return redirect('vente_liste')
    return render(request, 'boutique/confirmer_suppression.html', {'objet': vente, 'type': 'annulation_vente'})


# ─────────────────────────── FACTURES ────────────────────────────────

@login_required
def facture_liste(request):
    """Liste des factures avec filtres."""
    factures = Facture.objects.select_related('vente__vendeur').all()
    q = request.GET.get('q', '')
    if q:
        factures = factures.filter(
            Q(numero_facture__icontains=q) | Q(vente__client__icontains=q)
        )
    return render(request, 'boutique/facture_liste.html', {'factures': factures, 'q': q})

    
@login_required
def facture_telecharger(request, pk):
    """Téléchargement du PDF d'une facture. Régénère si absent."""
    facture = get_object_or_404(Facture, pk=pk)
    if not facture.fichier_pdf:
        # Régénération si le fichier est manquant
        pdf_bytes = generer_facture_pdf(facture)
        facture.fichier_pdf.save(f"{facture.numero_facture}.pdf", ContentFile(pdf_bytes), save=True)

    response = HttpResponse(facture.fichier_pdf.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{facture.numero_facture}.pdf"'
    return response


# ─────────────────────────── AUDIT ───────────────────────────────────

@login_required
@user_passes_test(est_admin)
def audit_liste(request):
    """Journal d'audit. Réservé aux administrateurs."""
    logs = JournalAudit.objects.select_related('utilisateur').all()
    date_debut = request.GET.get('date_debut')
    date_fin = request.GET.get('date_fin')
    action = request.GET.get('action')

    if date_debut:
        logs = logs.filter(date__date__gte=date_debut)
    if date_fin:
        logs = logs.filter(date__date__lte=date_fin)
    if action:
        logs = logs.filter(action=action)

    if request.GET.get('export') == 'csv':
        return _export_audit_csv(logs)

    return render(request, 'boutique/audit_liste.html', {
        'logs': logs[:500],
        'actions': JournalAudit.ACTION_CHOICES,
        'action_selected': action,
    })


def _export_audit_csv(logs):
    """Export CSV du journal d'audit."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="journal_audit.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Date', 'Utilisateur', 'Action', 'Détail', 'IP'])
    for log in logs:
        writer.writerow([
            log.date.strftime('%d/%m/%Y %H:%M:%S'),
            log.utilisateur.username if log.utilisateur else 'Inconnu',
            log.get_action_display(),
            log.detail,
            log.ip_address or '-',
        ])
    return response


# ─────────────────────────── STATISTIQUES ────────────────────────────

@login_required
def statistiques(request):
    """
    Page d'analyses et statistiques avec données pour Chart.js.
    Inclut : évolution CA, top produits, répartition par catégorie.
    """
    today = date.today()

    # CA des 12 derniers mois
    labels_mois = []
    data_ca = []
    for i in range(11, -1, -1):
        mois = today.replace(day=1) - timedelta(days=i * 30)
        debut = mois.replace(day=1)
        if debut.month == 12:
            fin = debut.replace(year=debut.year + 1, month=1, day=1)
        else:
            fin = debut.replace(month=debut.month + 1, day=1)
        ca = Vente.objects.filter(
            date__date__gte=debut, date__date__lt=fin, statut='VALIDEE'
        ).aggregate(t=Sum('total'))['t'] or 0
        labels_mois.append(debut.strftime('%b %Y'))
        data_ca.append(float(ca))

    # Top 10 produits par quantité vendue
    top = (
        LigneVente.objects
        .filter(vente__statut='VALIDEE')
        .values('produit__nom')
        .annotate(qty=Sum('quantite'))
        .order_by('-qty')[:10]
    )
    labels_top = [t['produit__nom'] for t in top]
    data_top = [t['qty'] for t in top]

    # Répartition CA par catégorie
    cat_data = (
        LigneVente.objects
        .filter(vente__statut='VALIDEE')
        .values('produit__categorie__nom')
        .annotate(ca=Sum('quantite'))
        .order_by('-ca')
    )
    labels_cat = [c['produit__categorie__nom'] or 'Sans catégorie' for c in cat_data]
    data_cat = [c['ca'] for c in cat_data]

    context = {
        'labels_mois': json.dumps(labels_mois),
        'data_ca': json.dumps(data_ca),
        'labels_top': json.dumps(labels_top),
        'data_top': json.dumps(data_top),
        'labels_cat': json.dumps(labels_cat),
        'data_cat': json.dumps(data_cat),
        'total_ca': sum(data_ca),
        'total_ventes': Vente.objects.filter(statut='VALIDEE').count(),
    }
    return render(request, 'boutique/statistiques.html', context)
