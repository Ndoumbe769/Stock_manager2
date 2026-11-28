import datetime
import io
from collections import defaultdict

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from companies.models import Company
from companies.templatetags.money import fcfa
from inventory.models import Stock, StockMovement, Transfer
from products.models import Product
from purchases.models import PurchaseOrder
from suppliers.models import Supplier
from warehouses.models import Warehouse

TODAY = datetime.date.today().isoformat()


class StockManagerFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        company = Company.objects.create(name='Boutique Test', address='Hamdallaye, Bamako')
        user = CustomUser.objects.create_user('Ndoumbetounkara', password='admin1234', role='admin', company=company)
        cls.w1 = Warehouse.objects.create(company=company, name='Boutique ACI 2000')
        cls.w2 = Warehouse.objects.create(company=company, name='Dépôt Kalaban Coura')
        cls.product = Product.objects.create(company=company, reference='ALI-001', name='Riz – sac 50 kg',
                                             unit='sac', purchase_price=19500, min_stock=20)
        cls.other = Product.objects.create(company=company, reference='TEL-001', name='Carte de recharge',
                                           purchase_price=950, min_stock=100)
        Stock.objects.create(warehouse=cls.w1, product=cls.product, quantity=8)
        Stock.objects.create(warehouse=cls.w2, product=cls.product, quantity=25)
        Stock.objects.create(warehouse=cls.w1, product=cls.other, quantity=12)
        cls.supplier = Supplier.objects.create(company=company, name='Établissements Coulibaly')
        cls.user = user

    def setUp(self):
        self.client.login(username='Ndoumbetounkara', password='admin1234')

    def qty(self, warehouse, product):
        return Stock.objects.get(warehouse=warehouse, product=product).quantity

    def test_all_pages_render(self):
        order = PurchaseOrder.objects.create(
            company=self.w1.company, order_number='T-1', supplier=self.supplier,
            warehouse=self.w1, order_date=datetime.date.today())
        company = self.w1.company
        names = [
            ('companies:dashboard', []), ('companies:dashboard_stats', []), ('companies:company_list', []),
            ('companies:company_create', []), ('companies:company_detail', [company.pk]),
            ('companies:company_edit', [company.pk]),
            ('accounts:profile', []), ('accounts:user_list', []), ('accounts:user_create', []),
            ('warehouses:warehouse_list', []), ('warehouses:warehouse_create', []),
            ('warehouses:warehouse_detail', [self.w1.pk]), ('warehouses:warehouse_edit', [self.w1.pk]),
            ('warehouses:warehouse_delete', [self.w1.pk]),
            ('products:product_list', []), ('products:product_create', []),
            ('products:product_detail', [self.product.pk]), ('products:product_edit', [self.product.pk]),
            ('products:product_delete', [self.product.pk]), ('products:category_list', []),
            ('products:category_create', []),
            ('suppliers:supplier_list', []), ('suppliers:supplier_create', []),
            ('suppliers:supplier_detail', [self.supplier.pk]), ('suppliers:supplier_edit', [self.supplier.pk]),
            ('purchases:order_list', []), ('purchases:order_create', []),
            ('purchases:order_detail', [order.pk]), ('purchases:order_edit', [order.pk]),
            ('purchases:reception_list', []),
            ('inventory:stock_list', []), ('inventory:stock_alerts', []), ('inventory:movement_list', []),
            ('inventory:transfer_list', []), ('inventory:transfer_create', []),
            ('inventory:stock_out_list', []), ('inventory:stock_out_create', []),
            ('reports:home', []), ('reports:stock', []), ('reports:movements', []), ('reports:orders', []),
            ('reports:export_stock_excel', []), ('reports:export_movements_excel', []),
        ]
        for name, args in names:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)

    def test_prices_in_fcfa(self):
        self.assertEqual(fcfa(19500), '19 500 FCFA')
        self.assertEqual(fcfa(None), '—')
        self.assertContains(self.client.get(reverse('products:product_list')), '19 500 FCFA')

    def test_login_page_and_safe_redirect(self):
        self.client.logout()
        resp = self.client.get(reverse('accounts:login'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'brand-logo')
        resp = self.client.post(reverse('accounts:login') + '?next=https://evil.example.com/',
                                {'username': 'Ndoumbetounkara', 'password': 'admin1234'})
        self.assertRedirects(resp, reverse('companies:dashboard'))
        self.client.logout()
        resp = self.client.post(reverse('accounts:login') + '?next=/products/',
                                {'username': 'Ndoumbetounkara', 'password': 'admin1234'})
        self.assertRedirects(resp, '/products/')

    def test_purchase_reception_updates_stock(self):
        self.client.post(reverse('purchases:order_create'), {
            'order_number': 'CMD-001', 'supplier': self.supplier.pk, 'warehouse': self.w1.pk, 'order_date': TODAY,
        })
        order = PurchaseOrder.objects.get(order_number='CMD-001')
        self.client.post(reverse('purchases:order_detail', args=[order.pk]),
                         {'add_line': '1', 'product': self.product.pk, 'quantity': 10, 'unit_price': '19500'})
        self.client.post(reverse('purchases:order_validate', args=[order.pk]))
        order.refresh_from_db()
        self.assertEqual(order.status, 'validated')
        self.assertEqual(self.client.get(reverse('purchases:reception_create', args=[order.pk])).status_code, 200)

        line = order.lines.get()
        self.client.post(reverse('purchases:reception_create', args=[order.pk]),
                         {'reception_date': TODAY, f'qty_{line.pk}': 4})
        order.refresh_from_db()
        self.assertEqual(order.status, 'partial')
        self.assertEqual(self.qty(self.w1, self.product), 8 + 4)

        # Dépasser le restant ne doit rien modifier
        self.client.post(reverse('purchases:reception_create', args=[order.pk]),
                         {'reception_date': TODAY, f'qty_{line.pk}': 99})
        self.assertEqual(self.qty(self.w1, self.product), 8 + 4)

        self.client.post(reverse('purchases:reception_create', args=[order.pk]),
                         {'reception_date': TODAY, f'qty_{line.pk}': 6})
        order.refresh_from_db()
        self.assertEqual(order.status, 'received')
        self.assertEqual(self.client.get(reverse('purchases:reception_detail',
                                                 args=[order.receptions.first().pk])).status_code, 200)

    def test_transfer_moves_stock_atomically(self):
        resp = self.client.post(reverse('inventory:transfer_create'), {
            'source_warehouse': self.w1.pk, 'destination_warehouse': self.w2.pk, 'transfer_date': TODAY,
            'product': [self.other.pk, self.product.pk], 'quantity': [3, 999],
        })
        transfer = Transfer.objects.get()
        self.assertRedirects(resp, reverse('inventory:transfer_detail', args=[transfer.pk]))
        self.client.post(reverse('inventory:transfer_validate', args=[transfer.pk]))
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, 'pending')
        # La 1re ligne ne doit pas avoir été appliquée seule
        self.assertEqual(self.qty(self.w1, self.other), 12)
        self.assertEqual(self.qty(self.w1, self.product), 8)

        transfer.lines.filter(product=self.product).update(quantity=2)
        self.client.post(reverse('inventory:transfer_validate', args=[transfer.pk]))
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, 'validated')
        self.assertEqual(self.qty(self.w1, self.other), 9)
        self.assertEqual(self.qty(self.w2, self.other), 3)
        self.assertEqual(self.qty(self.w2, self.product), 25 + 2)

    def test_stock_out(self):
        data = {'warehouse': self.w1.pk, 'product': self.product.pk, 'quantity': 3,
                'reason': 'Vente au comptoir', 'date': TODAY}
        self.client.post(reverse('inventory:stock_out_create'), data)
        self.assertEqual(self.qty(self.w1, self.product), 5)
        # Sortie supérieure au stock refusée
        self.client.post(reverse('inventory:stock_out_create'), {**data, 'quantity': 50})
        self.assertEqual(self.qty(self.w1, self.product), 5)


class SeedDemoTests(TestCase):
    def test_mali_demo_is_consistent(self):
        tatima = Company.objects.create(name='Tatima')
        out = io.StringIO()
        call_command('seed_demo', stdout=out)
        call_command('seed_demo', '--reset', stdout=out)

        company = Company.objects.get(name='Kanté Distribution SARL')
        self.assertIn('Bamako', company.address)
        self.assertTrue(Company.objects.filter(pk=tatima.pk).exists())
        self.assertEqual(Warehouse.objects.filter(company=company).count(), 4)
        self.assertGreater(PurchaseOrder.objects.filter(company=company).count(), 0)

        # Le stock de chaque magasin doit correspondre exactement à l'historique des mouvements
        sign = {'in': 1, 'transfer_in': 1, 'adjustment': 1, 'out': -1, 'transfer_out': -1}
        totals = defaultdict(int)
        for m in StockMovement.objects.filter(warehouse__company=company):
            totals[(m.warehouse_id, m.product_id)] += sign[m.movement_type] * m.quantity
        stocks = Stock.objects.filter(warehouse__company=company)
        for s in stocks:
            self.assertEqual(s.quantity, totals[(s.warehouse_id, s.product_id)], str(s))
            self.assertGreaterEqual(s.quantity, 0)
        self.assertTrue(any(s.status != 'normal' for s in stocks), 'la démo doit contenir des alertes')

        # Le tableau de bord affiche des entrées et des sorties sur la semaine
        CustomUser.objects.filter(username='Ndoumbetounkara').update(company=company)
        self.client.force_login(CustomUser.objects.get(username='Ndoumbetounkara'))
        chart = self.client.get(reverse('companies:dashboard_stats')).json()['chart']
        self.assertGreater(sum(chart['entries']), 0)
        self.assertGreater(sum(chart['exits']), 0)
