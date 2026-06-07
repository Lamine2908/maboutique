
"""
================================================================================
         DOCUMENTATION TECHNIQUE FINALE ET EXHAUSTIVE DE VIEWS.PY
                      APPLICATION : KHALIL BUSINESS
================================================================================

Ce fichier sert de guide de référence absolu pour la maintenance, la modification
ou l'explication du code de gestion de la boutique. Toutes les fonctions, variables,
mécanismes Django et choix d'optimisation y sont décortiqués ligne par ligne.

SOMMAIRE :
  1. ANALYSE PROFONDE DES IMPORTATIONS (DÉPENDANCES)
  2. MODULE UTILITAIRES ET SÉCURITÉ SYSTÈME
  3. MODULE AUTHENTIFICATION ET SESSIONS
  4. MODULE TABLEAU DE BORD (DASHBOARD)
  5. MODULE GESTION DES PRODUITS ET CATÉGORIES
  6. MODULE GESTION DES STOCKS (MOUVEMENTS ET EXPORT)
  7. MODULE COMMERCE ET VENTES (MOTEUR DE CAISSE AVANCÉ)
  8. MODULE FACTURES ET MOTEUR D'IMPRESSION PDF
  9. MODULE AUDIT (CONTRÔLE INTERNE)
  10. MODULE ANALYSES ET STATISTIQUES AVANCÉES
================================================================================
"""

# ──────────────────────────────────────────────────────────────────────────────
# 1. ANALYSE PROFONDE DES IMPORTATIONS (LES DÉPENDANCES)
# ──────────────────────────────────────────────────────────────────────────────
# Chaque bibliothèque importée joue un rôle crucial dans la stabilité et la 
# performance de l'application :
#
# - `csv` : Permet d'écrire et de structurer des données au format texte CSV pour
#   générer des rapports lisibles sous Microsoft Excel directement depuis le web.
# - `json` : Indispensable pour sérialiser (convertir) des listes et dictionnaires
#   Python en chaînes de caractères JSON afin qu'ils soient interprétés par 
#   le JavaScript du navigateur (ex: Chart.js ou moteurs d'autocomplétion).
# - `datetime (date, timedelta)` : Outils natifs de gestion du temps. `date.today()`
#   capte le jour actuel. `timedelta` applique des opérations arithmétiques sur 
#   les dates (ex: soustraire 7 jours ou 30 jours pour définir des plages).
# - `decimal (Decimal)` : Crucial pour les applications financières. Contrairement
#   aux nombres à virgule flottante (`float`), `Decimal` élimine les erreurs d'arrondi
#   binaire, garantissant des calculs stricts et exacts sur les montants en FCFA.
# - `django.shortcuts` (`render`, `redirect`, `get_object_or_404`) :
#   * `render` : Fusionne un dictionnaire de données (contexte) avec un template HTML.
#   * `redirect` : Redirige la navigation vers une autre URL (évite la double soumission).
#   * `get_object_or_404` : Sécurise la récupération d'un objet en base de données 
#     en renvoyant une erreur 404 propre si l'ID demandé n'existe pas.
# - `django.contrib.auth` : Gère la sécurité de l'application. `login_required` bloque
#   les accès anonymes. `user_passes_test` valide des conditions d'accès spécifiques.
#   `login` et `logout` manipulent directement les sessions utilisateurs en base de données.
# - `django.contrib.messages` : Système d'alertes temporaires (succès, info, warning)
#   affichées à l'écran de l'utilisateur après une action.
# - `django.http` (`HttpResponse`, `FileResponse`) :
#   * `HttpResponse` : Renvoie une réponse HTTP brute (texte, fichier CSV).
#   * `FileResponse` : Optimisé pour le streaming de fichiers lourds (comme les PDF).
# - `django.db.models` (`Sum`, `Count`, `Q`, `F`) : Moteur d'optimisation SQL.
#   * `Sum`, `Count` : Effectuent les calculs de masse directement sur le serveur SQL.
#   * `Q` : Permet d'écrire des requêtes complexes avec des opérateurs "OU" et "ET".
#   * `F` : Permet de comparer ou modifier deux colonnes d'une même ligne en base de 
#     données sans charger la valeur dans la mémoire du serveur Python.
# - `ContentFile` : Transforme des données binaires stockées en mémoire (les octets 
#   d'un PDF généré) en un fichier virtuel manipulable par les champs de fichiers Django.

# ──────────────────────────────────────────────────────────────────────────────
# 2. MODULE UTILITAIRES ET SÉCURITÉ SYSTÈME
# ──────────────────────────────────────────────────────────────────────────────

# def est_admin(user):
#   - Rôle : Vérificateur de privilèges.
#   - Fonctionnement : Analyse l'instance de l'utilisateur connecté. Retourne `True`
#     si l'utilisateur est superutilisateur (`is_superuser`) ou s'il fait partie
#     du personnel de gestion (`is_staff`). Utilisé comme barrière de sécurité.

# def journaliser(utilisateur, action, detail='', request=None):
#   - Rôle : Système de traçabilité et boîte noire (Audit) de l'application.
#   - Fonctionnement : Capture les détails de chaque action critique.
#   - Extraction de l'IP : Inspecte `HTTP_X_FORWARDED_FOR` dans les métadonnées de la
#     requête pour obtenir l'IP réelle du client si l'application est derrière un 
#     reverse-proxy (comme Render, Cloudflare ou Nginx). Si absent, se rabat sur
#     `REMOTE_ADDR`. Crée ensuite une ligne permanente dans la table `JournalAudit`.

# ──────────────────────────────────────────────────────────────────────────────
# 3. MODULE AUTHENTIFICATION ET SESSIONS
# ──────────────────────────────────────────────────────────────────────────────

# def login_view(request):
#   - Rôle : Gère l'accès sécurisé à l'application.
#   - Logique métier :
#     1. `if request.user.is_authenticated:` -> Si l'utilisateur est déjà connecté,
#        il est immédiatement redirigé vers le tableau de bord pour éviter de réafficher le formulaire.
#     2. `LoginForm(request, data=request.POST or None)` -> Instancie le formulaire.
#        Si la requête est en GET, le formulaire est vide. Si elle est en POST, il est chargé de données.
#     3. `if request.method == 'POST' and form.is_valid():` -> Valide la correspondance
#        du nom d'utilisateur et du mot de passe.
#     4. `user = form.get_user()` -> Réupère l'objet utilisateur authentifié.
#     5. `login(request, user)` -> Initialise officiellement la session de l'utilisateur.
#     6. `journaliser(...)` -> Enregistre l'événement 'CONNEXION' avec l'IP de provenance.
#     7. Un message de bienvenue est configuré, et l'utilisateur est redirigé.

# def logout_view(request):
#   - Rôle : Fermeture propre de la session.
#   - Logique métier : Si l'utilisateur est authentifié, l'action est consignée dans
#     l'audit (`'DECONNEXION'`). La fonction `logout(request)` détruit ensuite les
#     cookies de session côté client et supprime les données de session actives sur le serveur.

# ──────────────────────────────────────────────────────────────────────────────
# 4. MODULE TABLEAU DE BORD (DASHBOARD)
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def dashboard(request):
#   - Rôle : Centre de pilotage opérationnel et financier.
#   - Logique temporelle : Calcule le jour actuel (`today`), force le jour à 1 pour
#     trouver le début du mois en cours (`debut_mois`), et soustrait 6 jours à `today`
#     pour couvrir une période de 7 jours glissants (`debut_semaine`).
#   - Agrégations financières :
#     * `ventes_jour` et `ventes_mois` : Filtrent les enregistrements de la table
#       `Vente` sur la période voulue ayant le statut strict `'VALIDEE'`. L'instruction
#       `.aggregate(total=Sum('total'), count=Count('id'))` compile la somme financière
#       et le volume de factures en une seule requête SQL ultra-rapide.
#   - Alerte stock critique (Utilisation majeure de l'objet F) :
#     * Au lieu de faire une boucle Python gourmande, la requête utilise `F('seuil_alerte')`.
#       Cela permet d'ordonner à la base de données de comparer la colonne `quantite_stock`
#       avec la colonne `seuil_alerte` de la même ligne. Si la quantité est inférieure
#       ou égale, le produit est comptabilisé comme "en alerte".
#   - Analyse du Top 5 Produits :
#     * Analyse la table `LigneVente` sur le mois en cours. `.values('produit__nom')`
#       regroupe (GROUP BY en SQL) les lignes par nom de produit. `.annotate(total_vendu=Sum('quantite'))`
#       calcule le volume total vendu pour chaque produit groupe. `.order_by('-total_vendu')[:5]`
#       trie par ordre décroissant et extrait uniquement les 5 meilleurs.
#   - Construction du graphique des 7 derniers jours :
#     * Une boucle `for i in range(6, -1, -1):` génère les dates des 7 derniers jours du plus ancien au plus récent.
#     * Pour chaque jour, une requête SQL calcule le CA. L'opérateur `['t'] or 0` sécurise
#       le code : si aucune vente n'a eu lieu un jour donné, SQL renvoie `None`. Le `or 0`
#       force la valeur à zéro pour éviter un plantage du graphique en JavaScript.
#     * `json.dumps(labels_7j)` et `json.dumps(data_7j)` convertissent les listes Python
#       en tableaux de chaînes de caractères au format JSON, injectables directement dans 
#       les scripts Chart.js du template HTML.

# ──────────────────────────────────────────────────────────────────────────────
# 5. MODULE GESTION DES PRODUITS ET CATÉGORIES
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def produit_liste(request):
#   - Rôle : Moteur de recherche et catalogue dynamique des marchandises.
#   - Optimisation de performance : L'utilisation de `.select_related('categorie')`
#     indique à Django de réaliser immédiatement une jointure SQL (INNER JOIN). Ainsi,
#     les données de la catégorie sont récupérées en même temps que le produit. Cela évite
#     le problème de requêtes en cascade ($N+1$), où Django ferait une requête SQL 
#     supplémentaire pour chaque produit affiché afin de connaître sa catégorie.
#   - Filtres cumulatifs (Recherche) :
#     * `Q(nom__icontains=q) | Q(code_produit__icontains=q)` : Le symbole `|` applique
#       la condition logique "OU". On cherche si le mot-clé se trouve dans le nom du 
#       produit OU dans son code unique. Le suffixe `__icontains` rend la recherche
#       insensible à la casse (majuscules/minuscules).

# @login_required
# def produit_detail(request, pk):
#   - Rôle : Fiche signalétique d'un article et traçabilité de sa supply chain.
#   - Fonctionnement : Extrait le produit par sa clé primaire (`pk`). `produit.mouvements.all()[:20]`
#     utilise le `related_name` du modèle pour lister les 20 dernières entrées ou sorties 
#     de stock liées à ce produit spécifique afin de les afficher sous forme d'historique.

# @login_required
# def produit_creer(request) / produit_modifier(request, pk):
#   - Rôle : Formulaires d'écriture pour le catalogue.
#   - Spécificité technique : Le passage de `request.FILES` en paramètre du formulaire
#     est obligatoire pour intercepter et sauvegarder correctement les fichiers médias
#     (les images des produits) téléversés par l'utilisateur. En cas de validation, l'objet
#     est enregistré via `form.save()`, puis une entrée d'audit nominative est créée.

# @login_required
# @user_passes_test(est_admin)
# def produit_supprimer(request, pk):
#   - Rôle : Désactivation sécurisée d'un produit. Restreint aux administrateurs.
#   - Règle métier critique (Suppression logique) : On ne supprime JAMAIS physiquement
#     un produit de la base de données (`produit.delete()` n'est pas utilisé). Si on le
#     faisait, toutes les lignes de ventes passées et toutes les factures contenant ce
#     produit perdraient leur clé étrangère, provoquant des erreurs de d'intégrité ou effaçant 
#     l'historique comptable. On passe donc `produit.actif = False`. Le produit devient 
#     invisible dans la boutique mais l'historique financier reste intact.

# @login_required
# def categorie_liste(request):
#   - Rôle : Gestion du partitionnement des produits.
#   - Logique technique : `.annotate(nb_produits=Count('produits'))` ajoute dynamiquement
#     un champ virtuel `nb_produits` sur chaque catégorie lors de l'exécution de la requête 
#     SQL. La base de données compte le nombre d'articles rattachés, ce qui permet d'afficher 
#     le total à côté de chaque catégorie sur l'interface graphique.

# ──────────────────────────────────────────────────────────────────────────────
# 6. MODULE GESTION DES STOCKS (MOUVEMENTS ET EXPORT)
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def stock_liste(request):
#   - Rôle : Grand livre des mouvements de stocks.
#   - Intercepteur d'export : Si l'URL contient le paramètre `?export=csv`, la vue
#     stoppe l'affichage HTML et redirige le flux de données vers la fonction privée
#     `_export_stock_csv(mouvements)`.

# def _export_stock_csv(mouvements):
#   - Rôle : Générateur de tableurs CSV au standard francophone.
#   - Détails techniques fondamentaux :
#     1. `content_type='text/csv; charset=utf-8'` indique au navigateur qu'il s'agit d'un tableur.
#     2. `response.write('\ufeff')` : Écrit le **BOM UTF-8** (Byte Order Mark). C'est un marqueur 
#        invisible mais obligatoire pour que Microsoft Excel ouvre le fichier directement en 
#        reconnaissant les caractères accentués français sans corrompre le texte.
#     3. `delimiter=';'` : Utilise le point-virgule comme séparateur de colonnes, ce qui correspond
#        au standard de lecture d'Excel sur les systèmes d'exploitation en français.

# @login_required
# def stock_entree(request):
#   - Rôle : Ajustements manuels de stock (Entrées fournisseurs ou corrections d'inventaire).
#   - Logique de calcul du stock :
#     1. `stock_avant = produit.quantite_stock` : Capture l'état exact du stock avant modification.
#     2. `if type_mv == 'ENTREE':` -> Applique une addition relative (`+= quantite`).
#     3. `elif type_mv == 'AJUSTEMENT':` -> Réalise un remplacement absolu (`= quantite`). Cette 
#        action écrase l'ancienne valeur, ce qui est indispensable lors des inventaires physiques 
#        pour forcer le stock informatique à s'aligner sur le stock réel compté en rayon.
#     4. `produit.save()` met à jour le catalogue.
#     5. `MouvementStock.objects.create(...)` crée l'écriture comptable de stock justificative,
#        liée à l'utilisateur qui a fait la manipulation, suivie de la journalisation d'audit.

# ──────────────────────────────────────────────────────────────────────────────
# 7. MODULE COMMERCE ET VENTES (MOTEUR DE CAISSE AVANCÉ)
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def vente_liste(request):
#   - Rôle : Registre des ventes de la boutique.
#   - Optimisation : `.prefetch_related('lignes')` est utilisé ici. Contrairement à
#     `select_related` qui fait une jointure pour une relation simple (Un-à-Un),
#     `prefetch_related` est conçu pour les relations de type "Un-à-Plusieurs" (Une vente
#     possède plusieurs lignes de vente). Django effectue ici deux requêtes SQL distinctes
#     et ultra-optimisées, puis assemble le tout en mémoire. Cela évite de ralentir le
#     serveur lors de l'affichage de listes contenant des dizaines de lignes de panier.

# @login_required
# def vente_creer(request):
#   - Rôle : Le moteur de tunnel de commande / encaissement.
#   - Logique de transaction complexe :
#     1. `vente = vente_form.save(commit=False)` : Commande cruciale. Elle instancie l'objet 
#        `Vente` en mémoire Python mais **bloque son écriture immédiate en base de données**. 
#        Cela permet d'injecter des variables impossibles à deviner par le formulaire automatique,
#        comme l'identité du vendeur (`vente.vendeur = request.user`) et de forcer son statut 
#        à `'VALIDEE'`.
#     2. `vente.save()` : Écrit ensuite l'entête de la vente en base de données, générant ainsi 
#        son ID unique et son numéro de facture.
#     3. Parcours du `FormSet` : Le `FormSet` gère la liste dynamique des produits ajoutés au panier.
#     4. `if ligne_form.cleaned_data and not ligne_form.cleaned_data.get('DELETE'):` : Vérifie 
#        que la ligne de panier contient bien un produit et qu'elle n'a pas été cochée pour 
#        suppression par l'utilisateur dans l'interface avant de valider la commande.
#     5. `ligne.prix_unitaire = ligne.produit.prix_vente` : Sécurité tarifaire. On fige le prix 
#        de vente officiel du produit au moment précis de l'achat dans la ligne de facture. Si le 
#        prix du produit change dans le catalogue le mois suivant, le prix facturé ici ne bougera pas.
#     6. **Algorithme de déstockage automatique** :
#        * Récupère le produit, stocke sa quantité initiale.
#        * Soustrait la quantité achetée (`produit.quantite_stock -= ligne.quantite`).
#        * Sauvegarde la nouvelle quantité en base SQL.
#        * Crée une ligne historique dans la table `MouvementStock` avec le type `'SORTIE'`.
#     7. Cumul financier : Chaque sous-total de ligne est additionné au montant global (`total += ligne.sous_total`).
#     8. **Génération automatisée de la facture PDF** :
#        * Crée un enregistrement dans le modèle `Facture`.
#        * Exécute `generer_facture_pdf(facture)` qui compile la mise en page (logo, entête, lignes, total) 
#          et retourne le document sous forme de flux d'octets binaires (`pdf_bytes`).
#        * `facture.fichier_pdf.save(...)` utilise `ContentFile` pour matérialiser ces octets en un 
#          vrai fichier PDF, enregistré physiquement sur le disque du serveur.

# def _produits_json():
#   - Rôle : Flux de données pour l'interface de caisse.
#   - Fonctionnement : Extrait tous les produits actifs et disponibles (`quantite_stock__gt=0`). 
#     Renvoie uniquement les champs indispensables sous forme de texte JSON. Ce flux est lu par 
#     le JavaScript de l'interface de caisse pour permettre une recherche ultra-rapide et une 
#     autocomplétion des articles sans recharger la page.

# @login_required
# @user_passes_test(est_admin)
# def vente_annuler(request, pk):
#   - Rôle : Annulation d'une transaction erronée avec réapprovisionnement automatique. Restreint aux admins.
#   - Logique d'inversion comptable :
#     * La vue recherche la vente validée.
#     * Elle entame une boucle sur toutes les lignes d'articles (`vente.lignes.all()`) associées à cette vente.
#     * Pour chaque article acheté, elle prend la quantité et **la réinjecte (l'ajoute)** directement dans 
#       le stock actuel du produit au catalogue (`produit.quantite_stock += ligne.quantite`).
#     * Elle crée un mouvement de stock justificatif de type `'ANNULATION'`.
#     * Le statut de la vente bascule sur `'ANNULEE'`. La facture physique est conservée pour l'audit, 
#       mais son montant n'est plus comptabilisé dans le Chiffre d'Affaires de l'entreprise.

# ──────────────────────────────────────────────────────────────────────────────
# 8. MODULE FACTURES ET MOTEUR D'IMPRESSION PDF
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def facture_telecharger(request, pk):
#   - Rôle : Visualisation et téléchargement du reçu client.
#   - Système d'auto-guérison du système : Si pour une raison technique (erreur humaine, 
#     changement de serveur, dossier temporaire vidé) le fichier PDF lié à la facture est 
#     introuvable ou manquant (`if not facture.fichier_pdf:`), la vue ne plante pas. Elle 
#     intercepte l'anomalie de manière transparente, relance instantanément le script de 
#     génération de PDF en arrière-plan, recrée le fichier, le sauvegarde et poursuit sa route.
#   - Paramétrage de la réponse HTTP :
#     * `content_type='application/pdf'` informe le navigateur qu'il doit ouvrir un lecteur PDF.
#     * `Content-Disposition = 'inline; filename="..."'` : Le mot-clé **`inline`** est capital. 
#       Il ordonne au navigateur d'ouvrir le fichier PDF **directement dans un nouvel onglet** #       de l'écran de caisse pour une impression immédiate. Si on avait écrit `attachment`, le 
#       navigateur aurait téléchargé silencieusement le fichier dans le dossier "Téléchargements" 
#       de l'ordinateur, ralentissant le passage du client en caisse.

# ──────────────────────────────────────────────────────────────────────────────
# 9. MODULE AUDIT (CONTRÔLE INTERNE)
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# @user_passes_test(est_admin)
# def audit_liste(request):
#   - Rôle : Écran de contrôle et de surveillance de l'activité des employés. Restreint aux admins.
#   - Fonctionnement : Permet de filtrer la table `JournalAudit` par périodes précises et par 
#     type d'action. L'instruction `logs[:500]` applique un fractionnement (clipping) pour n'afficher 
#     que les 500 actions les plus récentes. Cela évite de saturer la mémoire du navigateur si l'historique 
#     contient des dizaines de milliers de lignes. Permet également de basculer vers un export CSV dédié.

# ──────────────────────────────────────────────────────────────────────────────
# 10. MODULE ANALYSES ET STATISTIQUES AVANCÉES
# ──────────────────────────────────────────────────────────────────────────────

# @login_required
# def statistiques(request):
#   - Rôle : Moteur décisionnel et d'analyse de rentabilité de la boutique.
#   - Algorithme du Chiffre d'Affaires sur 12 mois glissants :
#     * Une boucle recule dans le temps mois par mois (`for i in range(11, -1, -1):`).
#     * Elle isole le premier jour de chaque mois reculé (`debut`).
#     * Sécurité de changement d'année : Le bloc `if debut.month == 12:` calcule correctement la date
#       limite supérieure (`fin`) lorsque la boucle croise le mois de décembre, en faisant passer 
#       l'année à $année + 1$ et le mois à janvier. Cela empêche le système de générer une date impossible 
#       (comme un mois 13) qui ferait crasher l'application.
#     * Elle calcule le CA cumulé pour chaque segment mensuel et stocke le résultat.
#   - Top 10 Produits par volume de vente :
#     * Filtre les lignes de ventes validées, groupe par nom de produit, calcule la somme des 
#       quantités vendues, trie du plus grand au plus petit et extrait les 10 meilleurs résultats.
#   - Analyse sectorielle (Parts de marché par Catégorie) :
#     * `values('produit__categorie__nom')` : Réalise une double jointure SQL (depuis la ligne de 
#       vente vers le produit, puis du produit vers sa catégorie) pour grouper les résultats par 
#       nom de catégorie.
#     * Sécurité de données orphelines : L'instruction `c['produit__categorie__nom'] or 'Sans catégorie'` 
#       est une sécurité majeure. Si un produit a été enregistré par erreur sans catégorie, la valeur 
#       SQL renvoyée est `None`. Le script remplace cette valeur vide par le texte `'Sans catégorie'`, 
#       garantissant un affichage propre sur les graphiques circulaires de l'interface.