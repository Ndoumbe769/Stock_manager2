# StockManager

Application Django de gestion des stocks et des approvisionnements (multi-entreprises, multi-magasins).

## Fonctionnalités

- **Comptes** : connexion, profil, gestion des utilisateurs avec 3 rôles (Administrateur, Gestionnaire de stock, Responsable approvisionnements)
- **Entreprises** et **magasins**
- **Produits** et **catégories** (référence, unité, prix, seuil minimum)
- **Fournisseurs**
- **Commandes d'achat** : brouillon → validée → réception partielle ou totale (le stock est mis à jour automatiquement)
- **Stocks** : état par magasin, alertes (stock faible / rupture), historique des mouvements
- **Transferts** entre magasins (avec validation) et **sorties de stock**
- **Rapports** imprimables et **export Excel** (stocks, mouvements)
- **Tableau de bord** avec indicateurs et graphique des entrées/sorties sur 7 jours

## Installation (Windows)

```bash
py -m pip install -r requirements.txt
```

```bash
py manage.py migrate
```

```bash
py manage.py seed_demo
```

```bash
py manage.py runserver
```

Ouvrir ensuite http://localhost:8000/ .

La commande `seed_demo` crée une entreprise de démonstration malienne (Kanté Distribution SARL, Bamako) :
quatre magasins (ACI 2000, Hamdallaye, Lafiabougou, dépôt de Kalaban Coura), des produits courants avec leurs prix
en FCFA, des fournisseurs, une semaine d'activité (commandes, réceptions, transferts, ventes) et trois comptes de test
(un par rôle). `py manage.py seed_demo --reset` efface et recrée uniquement les données de cette entreprise. Leurs identifiants sont affichés à la fin de la commande et définis dans
`companies/management/commands/seed_demo.py`. Changez ces mots de passe avant toute utilisation réelle.

## Tests

```bash
py manage.py test companies
```

## Avant une mise en production

- Remplacer `SECRET_KEY` et mettre `DEBUG = False` dans `stockmanager_config/settings.py`
- Restreindre `ALLOWED_HOSTS`
- Lancer `py manage.py collectstatic`
