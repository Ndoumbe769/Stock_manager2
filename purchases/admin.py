from django.contrib import admin
from .models import PurchaseOrder, OrderLine, Reception, ReceptionLine


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'supplier', 'warehouse', 'order_date', 'status', 'company')
    list_filter = ('status', 'company')
    search_fields = ('order_number', 'supplier__name')
    inlines = [OrderLineInline]


class ReceptionLineInline(admin.TabularInline):
    model = ReceptionLine
    extra = 0


@admin.register(Reception)
class ReceptionAdmin(admin.ModelAdmin):
    list_display = ('order', 'reception_date', 'received_by')
    inlines = [ReceptionLineInline]
