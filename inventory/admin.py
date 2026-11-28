from django.contrib import admin
from .models import Stock, StockMovement, Transfer, TransferLine, StockOut

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'quantity', 'updated_at')
    list_filter = ('warehouse',)

@admin.register(StockMovement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'movement_type', 'quantity', 'date', 'user')
    list_filter = ('movement_type', 'warehouse')
    readonly_fields = ('date',)

@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):
    list_display = ('source_warehouse', 'destination_warehouse', 'transfer_date', 'status')
    list_filter = ('status',)

admin.site.register(TransferLine)
admin.site.register(StockOut)
