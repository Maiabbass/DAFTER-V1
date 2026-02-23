from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_index, name='index'),
    path('trial-balance/', views.trial_balance, name='trial_balance'),
    path('profit-loss/', views.profit_loss, name='profit_loss'),
    path('balance-sheet/', views.balance_sheet, name='balance_sheet'),
    path('cash-flow/', views.cash_flow, name='cash_flow'),
    path('account-statement/', views.account_statement, name='account_statement'),
    path('export/', views.export_report, name='export'),
]
