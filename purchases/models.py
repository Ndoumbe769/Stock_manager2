from django.db import models
from django.conf import settings
from django.db.models import Sum


class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Brouillon'),
        ('pending', 'En attente'),
        ('validated', 'Validée'),
        ('partial', 'Partiellement réceptionnée'),
        ('received', 'Entièrement réceptionnée'),
        ('cancelled', 'Annulée'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='purchase_orders',
        verbose_name='Entreprise'
    )
    order_number = models.CharField(max_length=50, verbose_name='Numéro de commande')
    supplier = models.ForeignKey(
        'suppliers.Supplier',
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name='Fournisseur'
    )
    warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name='Magasin destinataire'
    )
    order_date = models.DateField(verbose_name='Date de commande')
    expected_date = models.DateField(null=True, blank=True, verbose_name='Date de livraison prévue')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='Statut')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_orders',
        verbose_name='Créé par'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Commande d\'achat'
        verbose_name_plural = 'Commandes d\'achat'
        ordering = ['-created_at']
        unique_together = [['company', 'order_number']]

    def __str__(self):
        return f"Commande {self.order_number} - {self.supplier.name}"

    @property
    def total_amount(self):
        return self.lines.aggregate(
            total=Sum(models.F('quantity_ordered') * models.F('unit_price'))
        )['total'] or 0

    def update_status(self):
        lines = self.lines.all()
        if not lines.exists():
            return
        total_ordered = sum(l.quantity_ordered for l in lines)
        total_received = sum(l.quantity_received for l in lines)
        if total_received == 0:
            if self.status not in ('draft', 'pending', 'cancelled'):
                pass
        elif total_received >= total_ordered:
            self.status = 'received'
        else:
            self.status = 'partial'
        self.save(update_fields=['status'])


class OrderLine(models.Model):
    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='lines',
        verbose_name='Commande'
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='order_lines',
        verbose_name='Produit'
    )
    quantity_ordered = models.PositiveIntegerField(verbose_name='Quantité commandée')
    quantity_received = models.PositiveIntegerField(default=0, verbose_name='Quantité reçue')
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Prix unitaire')

    class Meta:
        verbose_name = 'Ligne de commande'
        verbose_name_plural = 'Lignes de commande'

    def __str__(self):
        return f"{self.product.name} x{self.quantity_ordered}"

    @property
    def quantity_remaining(self):
        return self.quantity_ordered - self.quantity_received

    @property
    def line_total(self):
        return self.quantity_ordered * self.unit_price


class Reception(models.Model):
    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='receptions',
        verbose_name='Commande'
    )
    reception_date = models.DateField(verbose_name='Date de réception')
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Réceptionné par'
    )
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Réception'
        verbose_name_plural = 'Réceptions'
        ordering = ['-reception_date']

    def __str__(self):
        return f"Réception du {self.reception_date} - {self.order.order_number}"


class ReceptionLine(models.Model):
    reception = models.ForeignKey(
        Reception,
        on_delete=models.CASCADE,
        related_name='lines',
        verbose_name='Réception'
    )
    order_line = models.ForeignKey(
        OrderLine,
        on_delete=models.CASCADE,
        related_name='reception_lines',
        verbose_name='Ligne de commande'
    )
    quantity_received = models.PositiveIntegerField(verbose_name='Quantité reçue')

    class Meta:
        verbose_name = 'Ligne de réception'
        verbose_name_plural = 'Lignes de réception'

    def __str__(self):
        return f"{self.order_line.product.name} x{self.quantity_received}"
