"""
Context processors for Daftar (دفتر) platform
"""

from core.models import Company, CompanyUser


def company_context(request):
    """Add company context to all templates"""
    context = {
        'current_company': None,
        'user_companies': [],
        'company_count': 0,
    }
    
    if request.user.is_authenticated:
        # Get current company from session
        current_company_id = request.session.get('current_company_id')
        if current_company_id:
            try:
                context['current_company'] = Company.objects.get(
                    id=current_company_id,
                    is_active=True
                )
            except Company.DoesNotExist:
                # Clear invalid company from session
                request.session.pop('current_company_id', None)
                request.session.pop('current_company_name', None)
        
        # Get user's companies
        if not request.user.is_superuser:
            # Get company IDs that user has access to and are active
            company_ids = CompanyUser.objects.filter(
                user=request.user,
                is_active=True,
                company__is_active=True
            ).values_list('company_id', flat=True)
            
            context['user_companies'] = Company.objects.filter(
                id__in=company_ids,
                is_active=True
            )
            context['company_count'] = context['user_companies'].count()
        else:
            # Superuser can access all companies
            context['user_companies'] = Company.objects.filter(is_active=True)
            context['company_count'] = context['user_companies'].count()
    
    return context
