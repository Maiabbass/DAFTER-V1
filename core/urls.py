"""
URL configuration for Core app
"""

from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Company selection
    path('select-company/', views.select_company_view, name='select_company'),
    path('switch-company/<int:company_id>/', views.switch_company_view, name='switch_company'),
]
