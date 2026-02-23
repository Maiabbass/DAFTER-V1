"""
Django admin configuration for Accounts models
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Account, DefaultAccount


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name_ar', 'account_type', 'parent', 'is_final', 'balance_display_admin', 'company', 'is_active')
    list_filter = ('account_type', 'is_final', 'is_active', 'company', 'created_at')
    search_fields = ('code', 'name_ar', 'description')
    ordering = ('company', 'code')
    readonly_fields = ('balance_debit', 'balance_credit', 'net_balance', 'created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات الحساب', {
            'fields': ('company', 'code', 'name_ar', 'account_type')
        }),
        ('التسلسل الهرمي', {
            'fields': ('parent', 'is_final')
        }),
        ('الوصف', {
            'fields': ('description',)
        }),
        ('الأرصدة', {
            'fields': ('balance_debit', 'balance_credit', 'net_balance'),
            'classes': ('collapse',)
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def balance_display_admin(self, obj):
        """Display balance with proper formatting for admin"""
        return obj.balance_display
    balance_display_admin.short_description = 'الرصيد'
    
    def net_balance(self, obj):
        """Display net balance"""
        balance = obj.net_balance
        color = 'green' if balance >= 0 else 'red'
        return format_html(
            '<span style="color: {};">{:,.2f}</span>',
            color,
            balance
        )
    net_balance.short_description = 'صافي الرصيد'
    
    def get_queryset(self, request):
        """Filter accounts by user's companies if not superuser"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        # Get user's companies
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(company_id__in=user_companies)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Filter parent accounts and company based on user permissions"""
        if db_field.name == "parent":
            # Filter parent accounts by same company
            if hasattr(request, '_obj_') and request._obj_:
                kwargs["queryset"] = Account.objects.filter(
                    company=request._obj_.company,
                    is_active=True
                )
        
        if db_field.name == "company":
            if not request.user.is_superuser:
                # Filter companies by user's access
                from core.models import CompanyUser
                user_companies = CompanyUser.objects.filter(
                    user=request.user,
                    is_active=True
                ).values_list('company_id', flat=True)
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                    id__in=user_companies,
                    is_active=True
                )
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def get_form(self, request, obj=None, **kwargs):
        # Store the object in request for use in formfield_for_foreignkey
        request._obj_ = obj
        return super().get_form(request, obj, **kwargs)


@admin.register(DefaultAccount)
class DefaultAccountAdmin(admin.ModelAdmin):
    list_display = ('company', 'usage_display', 'account', 'created_at')
    list_filter = ('usage', 'company', 'created_at')
    search_fields = ('account__name_ar', 'account__code')
    ordering = ('company', 'usage')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('الحساب الافتراضي', {
            'fields': ('company', 'usage', 'account')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def usage_display(self, obj):
        """Display usage in Arabic"""
        return obj.get_usage_display()
    usage_display.short_description = 'الاستخدام'
    
    def get_queryset(self, request):
        """Filter by user's companies if not superuser"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        # Get user's companies
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(company_id__in=user_companies)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Filter accounts and companies based on user permissions"""
        if db_field.name == "account":
            # Filter accounts by same company if company is selected
            if hasattr(request, '_obj_') and request._obj_ and request._obj_.company:
                kwargs["queryset"] = Account.objects.filter(
                    company=request._obj_.company,
                    is_final=True,  # Only final accounts can be default accounts
                    is_active=True
                )
        
        if db_field.name == "company":
            if not request.user.is_superuser:
                # Filter companies by user's access
                from core.models import CompanyUser
                user_companies = CompanyUser.objects.filter(
                    user=request.user,
                    is_active=True
                ).values_list('company_id', flat=True)
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                    id__in=user_companies,
                    is_active=True
                )
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def get_form(self, request, obj=None, **kwargs):
        # Store the object in request for use in formfield_for_foreignkey
        request._obj_ = obj
        return super().get_form(request, obj, **kwargs)