from django.contrib import admin
from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'manager', 'phone', 'is_active')
    list_filter = ('company', 'is_active')
    search_fields = ('name',)
