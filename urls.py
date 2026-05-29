from django.urls import path
from . import views

app_name = 'restaurant'

urlpatterns = [
    path('', views.home, name='home'),
    path('table/<slug:qr_code>/menu/', views.menu_by_table, name='menu_by_table'),
    path('order/<int:order_id>/success/', views.order_success, name='order_success'),
    path('reservations/', views.reservations, name='reservations'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/kitchen/', views.kitchen_display, name='kitchen_display'),
    path('staff/orders/<int:order_id>/status/<str:status>/', views.update_order_status, name='update_order_status'),
    path('staff/inventory/', views.inventory_dashboard, name='inventory_dashboard'),
    path('staff/analytics/', views.analytics_dashboard, name='analytics_dashboard'),
]
