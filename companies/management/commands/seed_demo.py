"""
Données de démonstration adaptées au Mali (Bamako et environs).

    py manage.py seed_demo            -> crée les données si elles n'existent pas
    py manage.py seed_demo --reset    -> efface puis recrée les données de l'entreprise de démo
                                         (les autres entreprises ne sont jamais touchées)

Toutes les entreprises, personnes et numéros de téléphone sont fictifs.
Les prix sont indicatifs, en francs CFA.
"""
import datetime
import random
from collections import defaultdict
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from companies.models import Company
from inventory.models import Stock, StockMovement, StockOut, Transfer, TransferLine
from products.models import Category, Product
from purchases.models import OrderLine, PurchaseOrder, Reception, ReceptionLine
from suppliers.models import Supplier
from warehouses.models import Warehouse

DEMO_COMPANY = {
    'name': 'Kanté Distribution SARL',
    'address': 'ACI 2000, Bamako, Mali',
    'phone': '+223 20 00 00 01',
}
LEGACY_DEMO_NAMES = ['Entreprise Démo']

# (identifiant, mot de passe initial, rôle, prénom, nom)
DEMO_USERS = [
    ('Ndoumbetounkara', 'admin1234', 'admin', 'Admin', 'Principal'),
    ('gestionnaire', 'gestion1234', 'gestionnaire', 'Moussa', 'Traoré'),
    ('responsable', 'appro1234', 'responsable', 'Aminata', 'Coulibaly'),
]

OTHER_COMPANIES = [
    ('Garage Mécanique Diarra', 'Magnambougou, Bamako, Mali', '+223 76 00 00 11'),
    ('Quincaillerie Bah & Frères', 'Badalabougou, Bamako, Mali', '+223 76 00 00 12'),
    ('Boutique Alimentation Maïga', 'Médina Coura, Bamako, Mali', '+223 76 00 00 13'),
    ('Télécom Services Sidibé', 'Sogoniko, Bamako, Mali', '+223 76 00 00 14'),
]

# clé : (nom, adresse, téléphone, gérant)
WAREHOUSES = {
    'kalaban': ('Dépôt Kalaban Coura', 'Kalaban Coura, route de Ségou, Bamako', '+223 70 00 00 21', 'gestionnaire'),
    'aci': ('Boutique ACI 2000', 'ACI 2000, près du marché, Bamako', '+223 70 00 00 22', 'Ndoumbetounkara'),
    'hamdallaye': ('Boutique Hamdallaye', 'Hamdallaye ACI, Bamako', '+223 70 00 00 23', 'responsable'),
    'lafiabougou': ('Magasin Lafiabougou', 'Lafiabougou, Bamako', '+223 70 00 00 24', None),
}

CATEGORIES = {
    'ALI': ('Alimentation', 'Produits de première nécessité'),
    'TEL': ('Téléphonie', 'Téléphones, accessoires et cartes de recharge'),
    'MOT': ('Pièces motos', 'Pièces et entretien des motos (Jakarta, Sanili…)'),
    'QUI': ('Quincaillerie', 'Matériaux de construction'),
}

# référence, nom, unité, prix d'achat, prix de vente, seuil minimum
PRODUCTS = [
    ('ALI-001', 'Riz brisé – sac 50 kg', 'sac', 19500, 21000, 20),
    ('ALI-002', 'Sucre en poudre – sac 50 kg', 'sac', 30000, 32500, 10),
    ('ALI-003', 'Huile végétale – bidon 20 L', 'bidon', 21000, 23000, 8),
    ('ALI-004', 'Lait en poudre – sachet 400 g', 'paquet', 1600, 2000, 30),
    ('ALI-005', 'Thé vert – paquet', 'paquet', 600, 750, 50),
    ('TEL-001', 'Carte de recharge 1 000 FCFA', 'pcs', 950, 1000, 200),
    ('TEL-002', 'Téléphone Android entrée de gamme', 'pcs', 42000, 48000, 5),
    ('TEL-003', 'Chargeur USB', 'pcs', 1500, 2500, 20),
    ('MOT-001', 'Huile moteur 4T – 1 L', 'l', 2800, 3500, 30),
    ('MOT-002', 'Kit chaîne moto', 'pcs', 5500, 7000, 10),
    ('MOT-003', 'Plaquettes de frein moto', 'pcs', 1800, 2500, 15),
    ('MOT-004', "Bougie d'allumage", 'pcs', 1000, 1500, 25),
    ('QUI-001', 'Ciment – sac 50 kg', 'sac', 5000, 5750, 40),
    ('QUI-002', 'Fer à béton Ø10 – barre 12 m', 'pcs', 3800, 4500, 30),
    ('QUI-003', 'Tôle ondulée – feuille', 'pcs', 4500, 5500, 20),
]

# Produits tenus dans chaque magasin
HOLDINGS = {
    'kalaban': ['ALI-001', 'ALI-002', 'ALI-003', 'ALI-004', 'ALI-005', 'QUI-001', 'QUI-002', 'QUI-003'],
    'aci': ['TEL-001', 'TEL-002', 'TEL-003', 'ALI-004', 'ALI-005', 'MOT-001', 'QUI-001'],
    'hamdallaye': ['ALI-001', 'ALI-002', 'ALI-003', 'ALI-004', 'ALI-005', 'TEL-001', 'TEL-003'],
    'lafiabougou': ['MOT-001', 'MOT-002', 'MOT-003', 'MOT-004', 'QUI-001', 'TEL-001'],
}

# Stocks finaux imposés pour avoir des alertes réalistes
FINAL_OVERRIDES = {
    ('hamdallaye', 'ALI-002'): 4,
    ('lafiabougou', 'QUI-001'): 0,
    ('aci', 'TEL-002'): 2,
    ('lafiabougou', 'MOT-002'): 6,
    ('kalaban', 'ALI-003'): 0,
}

SUPPLIERS = {
    'coulibaly': ('Établissements Coulibaly & Fils', 'Bakary Coulibaly', '+223 76 00 00 31', 'Grand Marché, Dabanani, Bamako'),
    'sahel': ('Sahel Télécom Distribution', 'Fatoumata Sidibé', '+223 76 00 00 32', 'Hamdallaye ACI 2000, Bamako'),
    'sangare': ('Pièces Motos Sangaré', 'Ibrahim Sangaré', '+223 76 00 00 33', 'Bagadadji, Bamako'),
    'keita': ('Matériaux Keïta', 'Seydou Keïta', '+223 76 00 00 34', 'Route de Bamako, Kati'),
}

# numéro, fournisseur, magasin, jour (0 = aujourd'hui), statut, [(réf, quantité commandée, quantité reçue)]
ORDERS = [
    ('CMD-2026-001', 'coulibaly', 'kalaban', -6, 'received',
     [('ALI-001', 60, 60), ('ALI-002', 30, 30), ('ALI-003', 20, 20), ('ALI-005', 100, 100)]),
    ('CMD-2026-002', 'keita', 'kalaban', -4, 'received',
     [('QUI-001', 150, 150), ('QUI-002', 80, 80), ('QUI-003', 50, 50)]),
    ('CMD-2026-003', 'sangare', 'lafiabougou', -2, 'received',
     [('MOT-001', 48, 48), ('MOT-002', 20, 20), ('MOT-003', 30, 30), ('MOT-004', 50, 50)]),
    ('CMD-2026-004', 'sahel', 'aci', -1, 'partial',
     [('TEL-001', 500, 500), ('TEL-003', 40, 0)]),
    ('CMD-2026-005', 'sahel', 'aci', 0, 'validated', [('TEL-002', 10, 0)]),
    ('CMD-2026-006', 'coulibaly', 'hamdallaye', 0, 'draft', [('ALI-004', 50, 0)]),
]

# source, destination, jour, statut, [(réf, quantité)]
TRANSFERS = [
    ('kalaban', 'hamdallaye', -3, 'validated', [('ALI-001', 10), ('ALI-002', 8), ('ALI-003', 5)]),
    ('kalaban', 'aci', -3, 'validated', [('QUI-001', 20)]),
    ('kalaban', 'lafiabougou', 0, 'pending', [('QUI-001', 30), ('ALI-001', 5)]),
]

SALE_REASONS = ['Vente au comptoir', 'Vente au détail', 'Vente client professionnel',
                'Commande client – Kati', 'Livraison chantier – Sébénikoro']


def at(day, hour, minute=0):
    d = timezone.localdate() + datetime.timedelta(days=day)
    return timezone.make_aware(datetime.datetime.combine(d, datetime.time(hour, minute)))


class Command(BaseCommand):
    help = "Crée une entreprise de démonstration malienne (magasins, produits, fournisseurs, une semaine d'activité)."

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help="Efface les données de l'entreprise de démo avant de les recréer.")

    @transaction.atomic
    def handle(self, *args, **options):
        company = (Company.objects.filter(name=DEMO_COMPANY['name']).first()
                   or Company.objects.filter(name__in=LEGACY_DEMO_NAMES).first())
        if company and options['reset']:
            self._wipe(company)
        if company is None:
            company = Company()
        for field, value in DEMO_COMPANY.items():
            setattr(company, field, value)
        company.save()

        for name, address, phone in OTHER_COMPANIES:
            Company.objects.get_or_create(name=name, defaults={'address': address, 'phone': phone})

        users = self._users(company)

        if Product.objects.filter(company=company).exists():
            self.stdout.write(self.style.WARNING(
                "Les données de démo existent déjà. Utilisez --reset pour les recréer."))
            self._print_accounts()
            return

        self._build(company, users)
        self.stdout.write(self.style.SUCCESS(f'Données de démonstration créées pour « {company.name} ».'))
        self._print_accounts()

    # ------------------------------------------------------------------
    def _wipe(self, company):
        StockMovement.objects.filter(warehouse__company=company).delete()
        StockOut.objects.filter(warehouse__company=company).delete()
        Transfer.objects.filter(company=company).delete()
        PurchaseOrder.objects.filter(company=company).delete()
        Stock.objects.filter(warehouse__company=company).delete()
        Product.objects.filter(company=company).delete()
        Category.objects.filter(company=company).delete()
        Supplier.objects.filter(company=company).delete()
        Warehouse.objects.filter(company=company).delete()

    def _users(self, company):
        users = {}
        for username, password, role, first, last in DEMO_USERS:
            user, created = CustomUser.objects.get_or_create(
                username=username, defaults={'role': role, 'company': company})
            if created:
                user.set_password(password)
                if role == 'admin':
                    user.is_staff = user.is_superuser = True
            if created or role != 'admin':
                user.first_name, user.last_name = first, last
            user.company = user.company or company
            user.save()
            users[username] = user
        return users

    def _print_accounts(self):
        self.stdout.write('Comptes de démonstration (mot de passe initial) :')
        for username, password, role, *_ in DEMO_USERS:
            self.stdout.write(f'  - {username} / {password}  ({role})')

    # ------------------------------------------------------------------
    def _build(self, company, users):
        rng = random.Random(223)
        admin = users['Ndoumbetounkara']

        wh = {}
        for key, (name, address, phone, manager) in WAREHOUSES.items():
            wh[key] = Warehouse.objects.create(company=company, name=name, address=address, phone=phone,
                                               manager=users.get(manager) if manager else None)

        cats = {code: Category.objects.create(company=company, name=n, description=d)
                for code, (n, d) in CATEGORIES.items()}
        prod = {}
        for ref, name, unit, buy, sell, min_stock in PRODUCTS:
            prod[ref] = Product.objects.create(
                company=company, reference=ref, name=name, category=cats[ref[:3]], unit=unit,
                purchase_price=Decimal(buy), sale_price=Decimal(sell), min_stock=min_stock)

        sup = {key: Supplier.objects.create(company=company, name=n, contact_name=c, phone=p, address=a)
               for key, (n, c, p, a) in SUPPLIERS.items()}

        # Stock final visé pour chaque produit tenu dans chaque magasin
        final = {}
        for w, refs in HOLDINGS.items():
            for ref in refs:
                min_stock = prod[ref].min_stock
                final[(w, ref)] = FINAL_OVERRIDES.get((w, ref), int(min_stock * rng.uniform(1.6, 3.5)))

        ins = defaultdict(int)
        outs = defaultdict(int)
        moves = []      # (date, magasin, réf, type, quantité, motif, référence)
        stock_outs = []  # (date, magasin, réf, quantité, motif)

        # Commandes et réceptions
        for number, s, w, day, status, lines in ORDERS:
            order = PurchaseOrder.objects.create(
                company=company, order_number=number, supplier=sup[s], warehouse=wh[w],
                order_date=timezone.localdate() + datetime.timedelta(days=day - 3),
                expected_date=timezone.localdate() + datetime.timedelta(days=day + 2),
                status=status, created_by=users['responsable'])
            order_lines = [OrderLine.objects.create(order=order, product=prod[ref], quantity_ordered=q,
                                                    quantity_received=r, unit_price=prod[ref].purchase_price)
                           for ref, q, r in lines]
            received = [(ol, r) for ol, (_, _, r) in zip(order_lines, lines) if r]
            if received:
                reception = Reception.objects.create(
                    order=order, reception_date=timezone.localdate() + datetime.timedelta(days=day),
                    received_by=users['gestionnaire'], notes='Livraison conforme.')
                for ol, r in received:
                    ReceptionLine.objects.create(reception=reception, order_line=ol, quantity_received=r)
                    ins[(w, ol.product.reference)] += r
                    moves.append((at(day, 9, rng.randint(0, 59)), w, ol.product.reference, 'in', r,
                                  f'Réception commande {number}', number))

        # Transferts
        for src, dst, day, status, lines in TRANSFERS:
            t = Transfer.objects.create(company=company, source_warehouse=wh[src], destination_warehouse=wh[dst],
                                        transfer_date=timezone.localdate() + datetime.timedelta(days=day),
                                        status=status, created_by=users['gestionnaire'],
                                        notes='Réapprovisionnement de la boutique.')
            for ref, q in lines:
                TransferLine.objects.create(transfer=t, product=prod[ref], quantity=q)
                if status == 'validated':
                    outs[(src, ref)] += q
                    ins[(dst, ref)] += q
                    when = at(day, 11, rng.randint(0, 59))
                    moves.append((when, src, ref, 'transfer_out', q, f'Transfert vers {wh[dst].name}', f'TR-{t.pk}'))
                    moves.append((when, dst, ref, 'transfer_in', q, f'Transfert depuis {wh[src].name}', f'TR-{t.pk}'))

        # Ventes de la semaine
        for day in range(-6, 1):
            for w, refs in HOLDINGS.items():
                for ref in rng.sample(refs, k=min(3, len(refs))):
                    q = max(1, int(prod[ref].min_stock * rng.uniform(0.05, 0.25)))
                    stock_outs.append((day, w, ref, q, rng.choice(SALE_REASONS)))
                    outs[(w, ref)] += q

        # Ventes complémentaires pour atteindre les stocks finaux imposés
        for key, target in FINAL_OVERRIDES.items():
            initial = target - ins[key] + outs[key]
            if initial < 0:
                stock_outs.append((0, key[0], key[1], -initial, 'Vente au comptoir'))
                outs[key] += -initial

        for day, w, ref, q, reason in stock_outs:
            StockOut.objects.create(warehouse=wh[w], product=prod[ref], quantity=q, reason=reason,
                                    date=timezone.localdate() + datetime.timedelta(days=day),
                                    created_by=users['gestionnaire'])
            moves.append((at(day, rng.randint(8, 18), rng.randint(0, 59)), w, ref, 'out', q, reason, ''))

        # Stock d'ouverture (inventaire) puis stocks finaux cohérents avec l'historique
        all_keys = set(final) | set(ins) | set(outs)
        for key in sorted(all_keys):
            target = final.get(key, 0)
            initial = target - ins[key] + outs[key]
            if initial < 0:
                target -= initial
                initial = 0
            if initial:
                moves.append((at(-7, 8), key[0], key[1], 'adjustment', initial, "Inventaire d'ouverture", 'INV-2026'))
            Stock.objects.create(warehouse=wh[key[0]], product=prod[key[1]], quantity=target)

        user_for = {'in': users['gestionnaire'], 'transfer_in': users['gestionnaire'],
                    'transfer_out': users['gestionnaire'], 'out': users['gestionnaire'], 'adjustment': admin}
        for when, w, ref, mtype, q, reason, reference in sorted(moves, key=lambda m: m[0]):
            m = StockMovement.objects.create(product=prod[ref], warehouse=wh[w], movement_type=mtype, quantity=q,
                                             user=user_for[mtype], reason=reason, reference=reference)
            StockMovement.objects.filter(pk=m.pk).update(date=when)
