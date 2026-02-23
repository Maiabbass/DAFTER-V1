"""
URL patterns for Invoice management
"""

from django.urls import path
from . import views

app_name = 'invoices'

urlpatterns = [
    # Invoice list and CRUD operations
    path('', views.invoice_list, name='list'),
    path('create/', views.invoice_create, name='create'),
    path('<int:pk>/', views.invoice_detail, name='detail'),
    path('<int:pk>/edit/', views.invoice_edit, name='edit'),
    path('<int:pk>/delete/', views.invoice_delete, name='delete'),
    path('<int:pk>/post/', views.invoice_post, name='post'),
    
    # AJAX endpoints
    path('ajax/material-info/', views.get_material_info, name='material_info'),
]
