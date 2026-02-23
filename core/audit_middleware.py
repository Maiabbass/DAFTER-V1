"""
Audit Middleware for Daftar (دفتر)

This middleware automatically captures user actions for audit logging.
"""

import json
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.utils import timezone
from .audit import AuditLogger, get_client_ip
from .models import Company
from invoices.models import Invoice
from receipts.models import Receipt
from journal.models import JournalEntry
from accounts.models import Account


class AuditLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to automatically log user actions
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)
    
    def __call__(self, request):
        # Store IP address in request for use in signal handlers
        request._audit_ip = get_client_ip(request)
        
        response = self.get_response(request)
        
        # Log certain HTTP actions
        if request.user.is_authenticated:
            self._log_request_actions(request, response)
        
        return response
    
    def _log_request_actions(self, request, response):
        """Log specific HTTP actions that should be audited"""
        
        # Only log successful responses
        if response.status_code >= 400:
            return
        
        path = request.path
        method = request.method
        user = request.user
        ip_address = getattr(request, '_audit_ip', None)
        company = self._get_current_company(request)
        
        # Log exports
        if 'export' in path and method == 'POST':
            report_type = request.POST.get('report_type', 'unknown')
            AuditLogger.log_export(
                user=user,
                report_type=report_type,
                company=company,
                ip_address=ip_address
            )
        
        # Log sensitive views (financial reports)
        elif any(keyword in path for keyword in ['/reports/', '/invoices/', '/receipts/']):
            if method == 'GET' and not path.endswith('/'):
                # This is likely a detail view
                self._log_view_action(request, path, user, company, ip_address)
    
    def _log_view_action(self, request, path, user, company, ip_address):
        """Log viewing of sensitive data"""
        try:
            # Extract model info from path
            if '/invoices/' in path:
                model_name = 'Invoice'
            elif '/receipts/' in path:
                model_name = 'Receipt'
            elif '/reports/' in path:
                # Don't log report views as they're handled separately
                return
            else:
                return
            
            # For now, just log the access without specific object ID
            # In a more sophisticated setup, you could parse the URL to get object ID
            AuditLogger.log_action(
                user=user,
                action=AuditLogger.ACTION_VIEW,
                model_name=model_name,
                object_id='',
                changes={'path': path, 'method': request.method},
                company=company,
                ip_address=ip_address
            )
        except Exception:
            # Fail silently to avoid breaking the application
            pass
    
    def _get_current_company(self, request):
        """Get current company from session"""
        company_id = request.session.get('current_company_id')
        if company_id:
            try:
                return Company.objects.get(id=company_id)
            except Company.DoesNotExist:
                pass
        return None


# Signal handlers for automatic audit logging

# Store original values before save for update tracking
_original_values = {}

@receiver(pre_save)
def store_original_values(sender, instance, **kwargs):
    """Store original values before save for audit tracking"""
    # Only track specific models
    if sender.__name__ not in ['Invoice', 'Receipt', 'JournalEntry', 'Account', 'Company', 'Material']:
        return
    
    if instance.pk:  # This is an update
        try:
            original = sender.objects.get(pk=instance.pk)
            key = f"{sender.__name__}_{instance.pk}"
            
            # Store relevant fields
            _original_values[key] = {}
            for field in instance._meta.fields:
                field_name = field.name
                if not field_name.startswith('_') and field_name not in ['updated_at']:
                    try:
                        _original_values[key][field_name] = getattr(original, field_name)
                    except Exception:
                        pass
        except Exception:
            pass


@receiver(post_save)
def log_model_save(sender, instance, created, **kwargs):
    """Log model save operations"""
    # Only track specific models
    if sender.__name__ not in ['Invoice', 'Receipt', 'JournalEntry', 'Account', 'Company', 'Material']:
        return
    
    # Get current user from thread-local storage or request
    user = getattr(instance, '_current_user', None)
    if not user:
        # Try to get user from common fields
        user = getattr(instance, 'created_by', None) or getattr(instance, 'updated_by', None)
    
    if not user:
        return  # Skip if no user context
    
    # Get company context
    company = getattr(instance, 'company', None)
    
    if created:
        # Log creation
        AuditLogger.log_create(
            user=user,
            model_instance=instance,
            company=company
        )
    else:
        # Log update
        key = f"{sender.__name__}_{instance.pk}"
        old_values = _original_values.get(key, {})
        
        new_values = {}
        for field in instance._meta.fields:
            field_name = field.name
            if not field_name.startswith('_') and field_name not in ['updated_at']:
                try:
                    new_values[field_name] = getattr(instance, field_name)
                except Exception:
                    pass
        
        AuditLogger.log_update(
            user=user,
            model_instance=instance,
            old_values=old_values,
            new_values=new_values,
            company=company
        )
        
        # Clean up stored values
        if key in _original_values:
            del _original_values[key]


@receiver(post_delete)
def log_model_delete(sender, instance, **kwargs):
    """Log model delete operations"""
    # Only track specific models
    if sender.__name__ not in ['Invoice', 'Receipt', 'JournalEntry', 'Account', 'Company', 'Material']:
        return
    
    # Get user context
    user = getattr(instance, '_current_user', None)
    if not user:
        return
    
    # Get company context
    company = getattr(instance, 'company', None)
    
    AuditLogger.log_delete(
        user=user,
        model_instance=instance,
        company=company
    )


@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log user login"""
    ip_address = get_client_ip(request)
    AuditLogger.log_login(
        user=user,
        ip_address=ip_address,
        success=True
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log user logout"""
    if user and user.is_authenticated:
        ip_address = get_client_ip(request)
        AuditLogger.log_logout(
            user=user,
            ip_address=ip_address
        )


# Helper function to set current user context for models
def set_current_user(instance, user):
    """Set current user context for audit logging"""
    instance._current_user = user
    return instance
