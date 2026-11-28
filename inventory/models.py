from django.db import models
from django.conf import settings
from django.db import transaction


class Stock(models.Model):
    warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.CASCADE,
        related_name='stocks',
        verbose_name='Magasin'
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='stocks',
        verbose_name='Produit'
    )
    quantity = models.IntegerField(default=0, verbose_name='Quantité disponible')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Stock'
        verbose_name_plural = 'Stocks'
        unique_together = [['warehouse', 'product']]
        ordering = ['product__name']

    def __str__(self):
        return f"{self.product.name} @ {self.warehouse.name}: {self.quantity}"

    @property
    def status(self):
        if self.quantity <= 0:
            return 'rupture'
        elif self.quantity <= self.product.min_stock:
            return 'faible'
        return 'normal'

    @property
    def shortage(self):
        return max(self.product.min_stock - self.quantity, 0)

    @property
    def status_display(self):
        return {'normal': 'Normal', 'faible': 'Stock faible', 'rupture': 'Rupture de stock'}[self.status]

    @property
    def status_color(self):
        return {'normal': 'success', 'faible': 'warning', 'rupture': 'danger'}[self.status]


class StockMovement(models.Model):
    TYPE_CHOICES = [
        ('in', 'Entrée'),
        ('out', 'Sortie'),
        ('transfer_in', 'Transfert entrant'),
        ('transfer_out', 'Transfert sortant'),
        ('adjustment', 'Ajustement'),
    ]

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='movements',
        verbose_name='Produit'
    )
    warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.PROTECT,
        related_name='movements',
        verbose_name='Magasin'
    )
    movement_type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='Type')
    quantity = models.IntegerField(verbose_name='Quantité')
    date = models.DateTimeField(auto_now_add=True, verbose_name='Date')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Utilisateur'
    )
    reason = models.CharField(max_length=255, blank=True, verbose_name='Motif')
    reference = models.CharField(max_length=100, blank=True, verbose_name='Référence document')

    class Meta:
        verbose_name = 'Mouvement de stock'
        verbose_name_plural = 'Mouvements de stock'
        ordering = ['-date']

    def __str__(self):
        return f"{self.get_movement_type_display()} - {self.product.name} - {self.quantity}"


class Transfer(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('validated', 'Validé'),
        ('cancelled', 'Annulé'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='transfers',
        verbose_name='Entreprise'
    )
    source_warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.PROTECT,
        related_name='transfers_out',
        verbose_name='Magasin de départ'
    )
    destination_warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.PROTECT,
        related_name='transfers_in',
        verbose_name='Magasin de destination'
    )
    transfer_date = models.DateField(verbose_name='Date du transfert')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Statut')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Créé par'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Transfert'
        verbose_name_plural = 'Transferts'
        ordering = ['-created_at']

    def __str__(self):
        return f"Transfert {self.source_warehouse.name} → {self.destination_warehouse.name}"


class TransferLine(models.Model):
    transfer = models.ForeignKey(
        Transfer,
        on_delete=models.CASCADE,
        related_name='lines',
        verbose_name='Transfert'
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        verbose_name='Produit'
    )
    quantity = models.PositiveIntegerField(verbose_name='Quantité')

    class Meta:
        verbose_name = 'Ligne de transfert'
        verbose_name_plural = 'Lignes de transfert'

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"


class StockOut(models.Model):
    warehouse = models.ForeignKey(
        'warehouses.Warehouse',
        on_delete=models.PROTECT,
        related_name='stock_outs',
        verbose_name='Magasin'
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='stock_outs',
        verbose_name='Produit'
    )
    quantity = models.PositiveIntegerField(verbose_name='Quantité sortie')
    reason = models.CharField(max_length=255, verbose_name='Motif')
    date = models.DateField(verbose_name='Date')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Responsable'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Sortie de stock'
        verbose_name_plural = 'Sorties de stock'
        ordering = ['-date']

    def __str__(self):
        return f"Sortie {self.product.name} x{self.quantity}"
