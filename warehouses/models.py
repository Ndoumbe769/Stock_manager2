from django.db import models
from django.conf import settings


class Warehouse(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='warehouses',
        verbose_name='Entreprise'
    )
    name = models.CharField(max_length=200, verbose_name='Nom du magasin')
    address = models.TextField(blank=True, verbose_name='Adresse')
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='managed_warehouses',
        verbose_name='Responsable'
    )
    phone = models.CharField(max_length=20, blank=True, verbose_name='Téléphone')
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Magasin'
        verbose_name_plural = 'Magasins'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.company.name})"
