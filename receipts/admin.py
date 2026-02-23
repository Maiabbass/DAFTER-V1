"""
Django admin configuration for Receipt models
"""

from django.contrib import admin
from .models import Receipt, PaymentMethod


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ('serial_number', 'receipt_type', 'account', 'amount', 'currency', 'date', 'status', 'company')
    list_filter = ('receipt_type', 'status', 'payment_method', 'company', 'date', 'created_at')
    search_fields = ('serial_number', 'account__name_ar', 'reference_number', 'notes')
    ordering = ('-date', '-created_at')
    readonly_fields = ('serial_number', 'amount_in_base', 'posted_at', 'posted_by', 'created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات الإيصال', {
            'fields': ('company', 'serial_number', 'receipt_type', 'date', 'status')
        }),
        ('الحساب والفاتورة', {
            'fields': ('account', 'invoice', 'payment_method', 'cash_account', 'reference_number')
        }),
        ('المبلغ', {
            'fields': ('amount', 'currency', 'currency_rate', 'amount_in_base')
        }),
        ('الترحيل', {
            'fields': ('posted_at', 'posted_by')
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(company_id__in=user_companies)


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ('name_ar', 'code', 'is_cash', 'company', 'is_active')
    list_filter = ('is_cash', 'is_active', 'company')
    search_fields = ('name_ar', 'code', 'description')
    ordering = ('company', 'name_ar')
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(company_id__in=user_companies)