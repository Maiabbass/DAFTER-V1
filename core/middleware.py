"""
Custom middleware for Daftar (دفتر) platform
"""

from django.shortcuts import redirect
from django.urls import reverse
from django.contrib.auth import logout
from core.models import CompanyUser


class CompanySelectionMiddleware:
    """Middleware to handle company selection for multi-tenant support"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        # Paths that don't require company selection
        self.exempt_paths = [
            '/auth/',
            '/admin/',
            '/static/',
            '/media/',
            '/select-company/',
            '/logout/',
        ]

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        # Skip middleware for exempt paths
        if any(request.path.startswith(path) for path in self.exempt_paths):
            return None
            
        # Skip for unauthenticated users
        if not request.user.is_authenticated:
            return None
            
        # Skip for superusers
        if request.user.is_superuser:
            return None
            
        # Check if user has selected a company
        current_company_id = request.session.get('current_company_id')
        
        if not current_company_id:
            # Get user's companies
            user_companies = CompanyUser.objects.filter(
                user=request.user,
                is_active=True
            ).select_related('company')
            
            if user_companies.count() == 0:
                # User has no companies - logout or redirect to error
                logout(request)
                return redirect('auth:login')
            elif user_companies.count() == 1:
                # Auto-select the only company
                company = user_companies.first().company
                request.session['current_company_id'] = company.id
                request.session['current_company_name'] = company.name
            else:
                # Redirect to company selection page
                return redirect('core:select_company')
                
        return None
