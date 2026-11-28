from django.urls import path
from . import views

app_name = 'purchases'

urlpatterns = [
    path('', views.order_list, name='order_list'),
    path('create/', views.order_create, name='order_create'),
    path('<int:pk>/', views.order_detail, name='order_detail'),
    path('<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('<int:pk>/validate/', views.order_validate, name='order_validate'),
    path('<int:pk>/cancel/', views.order_cancel, name='order_cancel'),
    path('<int:pk>/receive/', views.reception_create, name='reception_create'),
    path('lines/<int:pk>/delete/', views.order_line_delete, name='order_line_delete'),
    path('receptions/', views.reception_list, name='reception_list'),
    path('receptions/<int:pk>/', views.reception_detail, name='reception_detail'),
]
