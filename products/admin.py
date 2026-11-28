from django.contrib import admin
from .models import Category, Product

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'created_at')
    list_filter = ('company',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('reference', 'name', 'category', 'unit', 'purchase_price', 'min_stock', 'is_active')
    search_fields = ('reference', 'name')
    list_filter = ('company', 'category', 'is_active')
