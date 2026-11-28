from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'get_full_name', 'role', 'company', 'is_active')
    list_filter = ('role', 'company', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Informations StockManager', {'fields': ('role', 'company', 'phone', 'avatar')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations StockManager', {'fields': ('role', 'company', 'phone')}),
    )
