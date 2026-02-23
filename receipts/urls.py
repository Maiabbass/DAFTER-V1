from django.urls import path
from . import views

app_name = 'receipts'

urlpatterns = [
    path('', views.receipt_list, name='list'),
    path('create/', views.receipt_create, name='create'),
    path('<int:pk>/', views.receipt_detail, name='detail'),
    path('<int:pk>/edit/', views.receipt_edit, name='edit'),
    path('<int:pk>/delete/', views.receipt_delete, name='delete'),
    path('<int:pk>/post/', views.receipt_post, name='post'),
    path('invoice-lookup/', views.invoice_lookup, name='invoice_lookup'),
]
