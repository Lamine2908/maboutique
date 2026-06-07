# 🏪 Ma Boutique — Système de Gestion

Application web complète de gestion de boutique développée avec **Django**, **Tailwind CSS**, **Chart.js** et **ReportLab**.

## ✨ Fonctionnalités

- **Produits** : CRUD complet, codes auto-générés, alertes stock faible
- **Catégories** : Organisation des produits
- **Stock** : Entrées, sorties automatiques, historique complet, export CSV
- **Ventes** : Création multi-produits, calcul automatique, annulation sécurisée
- **Factures** : Génération PDF automatique (ReportLab), archivage permanent
- **Statistiques** : Dashboard interactif Chart.js, CA mensuel, top produits
- **Audit** : Journal complet de toutes les actions, export CSV
- **Rôles** : Administrateur (staff) et Gestionnaire

---

## 🚀 Installation locale

```bash
# 1. Cloner le projet
git clone <repo-url>
cd boutique_project

# 2. Environnement virtuel
python -m venv venv
source venv/bin/activate  # Windows : venv\Scripts\activate

# 3. Dépendances
pip install -r requirements.txt

# 4. Base de données
python manage.py migrate

# 5. Superutilisateur
python manage.py createsuperuser

# 6. Lancer
python manage.py runserver
```

Accès : http://127.0.0.1:8000

---

## 🌐 Déploiement sur Render (gratuit)

1. Pousser le code sur GitHub
2. Créer un **Web Service** sur [render.com](https://render.com)
3. Paramètres :
   - **Build Command** : `chmod +x build.sh && ./build.sh`
   - **Start Command** : `gunicorn config.wsgi`
4. Variables d'environnement à configurer :
   - `SECRET_KEY` : clé secrète Django (ex: générer avec `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
   - `DEBUG` : `False`
   - `DJANGO_SUPERUSER_USERNAME` : `admin`
   - `DJANGO_SUPERUSER_PASSWORD` : votre mot de passe
   - `DJANGO_SUPERUSER_EMAIL` : votre email

---

## 📁 Structure du projet

```
boutique_project/
├── config/
│   ├── settings.py       # Configuration Django
│   ├── urls.py           # URLs racine
│   └── wsgi.py           # Point d'entrée WSGI
├── boutique/
│   ├── models.py         # Modèles : Produit, Vente, Facture, Audit…
│   ├── views.py          # Toutes les vues
│   ├── forms.py          # Formulaires
│   ├── urls.py           # Routes boutique
│   ├── admin.py          # Interface admin Django
│   ├── pdf_facture.py    # Génération PDF ReportLab
│   └── templates/boutique/
│       ├── dashboard.html
│       ├── produit_*.html
│       ├── vente_*.html
│       ├── facture_*.html
│       ├── statistiques.html
│       └── audit_liste.html
├── templates/
│   ├── base.html         # Layout principal (sidebar + navbar)
│   └── registration/login.html
├── static/               # CSS, JS custom
├── requirements.txt
├── Procfile              # Pour Render/Heroku
└── build.sh              # Script de build
```

---

## 🛡️ Sécurité

- CSRF activé sur tous les formulaires
- Toutes les routes protégées par `@login_required`
- Actions admin réservées aux staff (`@user_passes_test(est_admin)`)
- Factures non supprimables (conformité audit)
- Journal d'audit immuable (lecture seule)
- WhiteNoise pour les fichiers statiques (sans nginx)

---

## 🎨 Design

- **Tailwind CSS** via CDN
- Palette : blanc / gris / bleu foncé `#1e3a5f`
- Sidebar fixe responsive
- Cartes avec animations légères
- Tableaux épurés

---

## 📦 Dépendances principales

| Package | Usage |
|---------|-------|
| Django | Framework web |
| gunicorn | Serveur WSGI production |
| whitenoise | Fichiers statiques |
| reportlab | Génération PDF |
| Pillow | Gestion images |
| django-crispy-forms | Formulaires Bootstrap 5 |

---

## 📝 Licence

Usage interne boutique — libre d'adaptation.
# maboutique
