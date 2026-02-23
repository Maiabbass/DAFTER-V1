"""
Audit Logging Services for Daftar (دفتر)

This module provides services for comprehensive audit logging 
of all user actions in the system.
"""

import json
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from .models import AuditLog, Company


class AuditLogger:
    """Service class for audit logging"""
    
    ACTION_CREATE = 'create'
    ACTION_UPDATE = 'update' 
    ACTION_DELETE = 'delete'
    ACTION_LOGIN = 'login'
    ACTION_LOGOUT = 'logout'
    ACTION_VIEW = 'view'
    ACTION_EXPORT = 'export'
    ACTION_POST = 'post'
    ACTION_CANCEL = 'cancel'
    ACTION_APPROVE = 'approve'
    ACTION_REJECT = 'reject'
    
    @classmethod
    def log_action(cls, 
                   user, 
                   action, 
                   model_instance=None, 
                   model_name=None, 
                   object_id=None,
                   changes=None, 
                   company=None, 
                   ip_address=None,
                   additional_info=None):
        """
        Log an audit action
        
        Args:
            user: User performing the action
            action: Action type (create, update, delete, etc.)
            model_instance: Django model instance being acted upon
            model_name: Name of the model (if model_instance not provided)
            object_id: ID of the object (if model_instance not provided)
            changes: Dictionary of changes made
            company: Company context
            ip_address: IP address of the user
            additional_info: Additional information to log
        """
        
        # Extract model info
        if model_instance:
            model_name = model_instance.__class__.__name__
            object_id = str(model_instance.pk)
            # Try to get company from model instance
            if hasattr(model_instance, 'company') and not company:
                company = model_instance.company
        
        # Get current company from session if not provided
        if not company and hasattr(user, 'current_company'):
            company = user.current_company
        
        # Prepare changes data
        changes_data = changes or {}
        if additional_info:
            changes_data.update(additional_info)
        
        # Create audit log entry
        audit_log = AuditLog.objects.create(
            model_name=model_name or 'Unknown',
            object_id=object_id or '',
            action=action,
            performed_by=user,
            changes=changes_data,
            company=company,
            ip_address=ip_address
        )
        
        return audit_log
    
    @classmethod
    def log_create(cls, user, model_instance, company=None, ip_address=None):
        """Log creation of a model instance"""
        changes = cls._get_model_data(model_instance)
        return cls.log_action(
            user=user,
            action=cls.ACTION_CREATE,
            model_instance=model_instance,
            changes={'created': changes},
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def log_update(cls, user, model_instance, old_values=None, new_values=None, company=None, ip_address=None):
        """Log update of a model instance"""
        changes = {}
        
        if old_values and new_values:
            for field, new_value in new_values.items():
                old_value = old_values.get(field)
                if old_value != new_value:
                    changes[field] = {
                        'old': cls._serialize_value(old_value),
                        'new': cls._serialize_value(new_value)
                    }
        else:
            # Fallback: just log that an update occurred
            changes = {'updated_at': str(timezone.now())}
        
        return cls.log_action(
            user=user,
            action=cls.ACTION_UPDATE,
            model_instance=model_instance,
            changes=changes,
            company=company,
            ip_address=ip_address
        )
    
    @classmethod 
    def log_delete(cls, user, model_instance, company=None, ip_address=None):
        """Log deletion of a model instance"""
        changes = cls._get_model_data(model_instance)
        return cls.log_action(
            user=user,
            action=cls.ACTION_DELETE,
            model_instance=model_instance,
            changes={'deleted': changes},
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def log_login(cls, user, ip_address=None, success=True):
        """Log user login attempt"""
        return cls.log_action(
            user=user,
            action=cls.ACTION_LOGIN,
            model_name='User',
            object_id=str(user.pk),
            changes={'success': success, 'timestamp': str(timezone.now())},
            ip_address=ip_address
        )
    
    @classmethod
    def log_logout(cls, user, ip_address=None):
        """Log user logout"""
        return cls.log_action(
            user=user,
            action=cls.ACTION_LOGOUT,
            model_name='User',
            object_id=str(user.pk),
            changes={'timestamp': str(timezone.now())},
            ip_address=ip_address
        )
    
    @classmethod
    def log_view(cls, user, model_instance, company=None, ip_address=None):
        """Log viewing of sensitive data"""
        return cls.log_action(
            user=user,
            action=cls.ACTION_VIEW,
            model_instance=model_instance,
            changes={'viewed_at': str(timezone.now())},
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def log_export(cls, user, report_type, filters=None, company=None, ip_address=None):
        """Log report export"""
        changes = {
            'report_type': report_type,
            'exported_at': str(timezone.now())
        }
        if filters:
            changes['filters'] = filters
            
        return cls.log_action(
            user=user,
            action=cls.ACTION_EXPORT,
            model_name='Report',
            object_id=report_type,
            changes=changes,
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def log_post(cls, user, model_instance, company=None, ip_address=None):
        """Log posting of financial documents (invoices, receipts)"""
        return cls.log_action(
            user=user,
            action=cls.ACTION_POST,
            model_instance=model_instance,
            changes={
                'posted_at': str(timezone.now()),
                'status': 'posted'
            },
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def log_cancel(cls, user, model_instance, reason=None, company=None, ip_address=None):
        """Log cancellation of documents"""
        changes = {
            'cancelled_at': str(timezone.now()),
            'status': 'cancelled'
        }
        if reason:
            changes['reason'] = reason
            
        return cls.log_action(
            user=user,
            action=cls.ACTION_CANCEL,
            model_instance=model_instance,
            changes=changes,
            company=company,
            ip_address=ip_address
        )
    
    @classmethod
    def _get_model_data(cls, instance):
        """Extract relevant data from model instance for logging"""
        data = {}
        
        # Common fields to log
        important_fields = [
            'id', 'name', 'name_ar', 'code', 'serial_number', 
            'amount', 'total_amount', 'status', 'date', 'email'
        ]
        
        for field in important_fields:
            if hasattr(instance, field):
                value = getattr(instance, field)
                data[field] = cls._serialize_value(value)
        
        # Add model-specific fields
        model_name = instance.__class__.__name__.lower()
        
        if model_name == 'invoice':
            data.update({
                'invoice_type': getattr(instance, 'invoice_type', None),
                'payment_method': getattr(instance, 'payment_method', None),
                'account': str(getattr(instance, 'account', None)),
            })
        elif model_name == 'receipt':
            data.update({
                'receipt_type': getattr(instance, 'receipt_type', None),
                'payment_method': getattr(instance, 'payment_method', None),
                'account': str(getattr(instance, 'account', None)),
            })
        elif model_name == 'account':
            data.update({
                'account_type': getattr(instance, 'account_type', None),
                'parent': str(getattr(instance, 'parent', None)),
                'is_final': getattr(instance, 'is_final', None),
            })
        
        return data
    
    @classmethod
    def _serialize_value(cls, value):
        """Serialize a value for JSON storage"""
        if value is None:
            return None
        elif hasattr(value, 'pk'):
            return str(value)
        elif hasattr(value, 'isoformat'):  # datetime
            return value.isoformat()
        else:
            return str(value)


class AuditQueryService:
    """Service for querying audit logs"""
    
    @classmethod
    def get_user_activity(cls, user, company=None, days=30):
        """Get recent activity for a specific user"""
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        queryset = AuditLog.objects.filter(
            performed_by=user,
            timestamp__gte=since
        ).order_by('-timestamp')
        
        if company:
            queryset = queryset.filter(company=company)
        
        return queryset
    
    @classmethod
    def get_object_history(cls, model_instance, company=None):
        """Get audit history for a specific object"""
        model_name = model_instance.__class__.__name__
        object_id = str(model_instance.pk)
        
        queryset = AuditLog.objects.filter(
            model_name=model_name,
            object_id=object_id
        ).order_by('-timestamp')
        
        if company:
            queryset = queryset.filter(company=company)
        
        return queryset
    
    @classmethod
    def get_company_activity(cls, company, days=30):
        """Get recent activity for a company"""
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        return AuditLog.objects.filter(
            company=company,
            timestamp__gte=since
        ).order_by('-timestamp')
    
    @classmethod
    def get_security_events(cls, company=None, days=7):
        """Get security-related events"""
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        security_actions = [
            AuditLogger.ACTION_LOGIN,
            AuditLogger.ACTION_LOGOUT,
            AuditLogger.ACTION_DELETE,
            AuditLogger.ACTION_EXPORT
        ]
        
        queryset = AuditLog.objects.filter(
            action__in=security_actions,
            timestamp__gte=since
        ).order_by('-timestamp')
        
        if company:
            queryset = queryset.filter(company=company)
        
        return queryset
    
    @classmethod
    def get_financial_events(cls, company, days=30):
        """Get financial transaction events"""
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        financial_models = ['Invoice', 'Receipt', 'JournalEntry']
        
        return AuditLog.objects.filter(
            company=company,
            model_name__in=financial_models,
            timestamp__gte=since
        ).order_by('-timestamp')


# Utility function to get client IP
def get_client_ip(request):
    """Extract client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
