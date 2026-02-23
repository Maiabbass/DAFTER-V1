"""
URL configuration for Daftar (دفتر) project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

def home_redirect(request):
    return redirect('auth:login')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_redirect, name='home'),
    
    # Authentication URLs
    path('auth/', include('core.auth_urls')),
    
    # Core URLs
    path('', include('core.urls')),
    
    # Dashboard URLs
    path('dashboard/', include('core.dashboard_urls')),
    
    # Audit URLs
    path('audit/', include('core.audit_urls')),
    
    # App URLs
    # path('accounts/', include('accounts.urls')),
    # path('catalog/', include('catalog.urls')),
    path('invoices/', include('invoices.urls')),
    path('receipts/', include('receipts.urls')),
    # path('journal/', include('journal.urls')),
    path('reports/', include('reports.urls')),
    path('analysis/', include('analysis.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
