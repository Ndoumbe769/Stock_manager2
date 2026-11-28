from django.db import models


class Category(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='categories',
        verbose_name='Entreprise'
    )
    name = models.CharField(max_length=100, verbose_name='Nom')
    description = models.TextField(blank=True, verbose_name='Description')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'
        ordering = ['name']
        unique_together = [['company', 'name']]

    def __str__(self):
        return self.name


class Product(models.Model):
    UNIT_CHOICES = [
        ('pcs', 'Pièce(s)'),
        ('kg', 'Kilogramme'),
        ('l', 'Litre'),
        ('m', 'Mètre'),
        ('sac', 'Sac'),
        ('bidon', 'Bidon'),
        ('paquet', 'Paquet'),
        ('boite', 'Boîte'),
        ('carton', 'Carton'),
        ('palette', 'Palette'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Entreprise'
    )
    reference = models.CharField(max_length=50, verbose_name='Référence')
    name = models.CharField(max_length=200, verbose_name='Nom du produit')
    description = models.TextField(blank=True, verbose_name='Description')
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='products',
        verbose_name='Catégorie'
    )
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='pcs', verbose_name='Unité')
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='Prix d\'achat')
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name='Prix de vente')
    min_stock = models.PositiveIntegerField(default=0, verbose_name='Seuil minimum')
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Date de création')

    class Meta:
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
        ordering = ['name']
        unique_together = [['company', 'reference']]

    def __str__(self):
        return f"[{self.reference}] {self.name}"
