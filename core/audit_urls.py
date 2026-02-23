from django.urls import path
from . import audit_views

app_name = 'audit'

urlpatterns = [
    path('', audit_views.audit_log_index, name='index'),
    path('logs/', audit_views.audit_log_list, name='logs'),
    path('logs/<int:log_id>/', audit_views.audit_log_detail, name='detail'),
    path('user-activity/', audit_views.user_activity, name='user_activity'),
    path('object-history/', audit_views.object_history, name='object_history'),
    path('security-events/', audit_views.security_events, name='security_events'),
    path('export/', audit_views.export_audit_logs, name='export'),
]
