from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('stocks/', views.stock_list, name='stock_list'),
    path('stocks/alerts/', views.stock_alerts, name='stock_alerts'),
    path('movements/', views.movement_list, name='movement_list'),
    path('transfers/', views.transfer_list, name='transfer_list'),
    path('transfers/create/', views.transfer_create, name='transfer_create'),
    path('transfers/<int:pk>/', views.transfer_detail, name='transfer_detail'),
    path('transfers/<int:pk>/validate/', views.transfer_validate, name='transfer_validate'),
    path('stock-out/', views.stock_out_list, name='stock_out_list'),
    path('stock-out/create/', views.stock_out_create, name='stock_out_create'),
]
