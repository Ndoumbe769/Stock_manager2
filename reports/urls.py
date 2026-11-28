from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_home, name='home'),
    path('stock/', views.report_stock, name='stock'),
    path('movements/', views.report_movements, name='movements'),
    path('orders/', views.report_orders, name='orders'),
    path('export/stock/excel/', views.export_stock_excel, name='export_stock_excel'),
    path('export/movements/excel/', views.export_movements_excel, name='export_movements_excel'),
]
