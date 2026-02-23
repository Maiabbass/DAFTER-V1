from django.urls import path
from . import views

app_name = 'analysis'

urlpatterns = [
    path('', views.analysis_dashboard, name='dashboard'),
    path('trends/', views.financial_trends, name='trends'),
    path('insights/', views.business_insights, name='insights'),
    path('ai-coaching/', views.ai_coaching, name='ai_coaching'),
    path('api/data/', views.api_analysis_data, name='api_data'),
]
