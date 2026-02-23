"""
Django admin configuration for Invoice models
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Invoice, InvoiceLine


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 1
    fields = ('line_number', 'material', 'quantity', 'unit_price', 'line_total')
    readonly_fields = ('line_total',)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('serial_number', 'invoice_type', 'account', 'date', 'total_amount', 'currency', 'status', 'company')
    list_filter = ('invoice_type', 'status', 'payment_method', 'company', 'date', 'created_at')
    search_fields = ('serial_number', 'account__name_ar', 'notes')
    ordering = ('-date', '-created_at')
    readonly_fields = ('serial_number', 'subtotal', 'total_amount', 'created_at', 'updated_at')
    inlines = [InvoiceLineInline]
    
    fieldsets = (
        ('معلومات الفاتورة', {
            'fields': ('company', 'serial_number', 'invoice_type', 'account', 'date')
        }),
        ('العملة والدفع', {
            'fields': ('currency', 'currency_rate', 'payment_method', 'cash_account')
        }),
        ('المبالغ', {
            'fields': ('subtotal', 'discount_type', 'discount_value', 'discount_amount', 'tax_amount', 'total_amount', 'paid_amount'),
            'classes': ('collapse',)
        }),
        ('الحالة', {
            'fields': ('status', 'posted_at')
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
        """Filter invoices by user's companies if not superuser"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(company_id__in=user_companies)


@admin.register(InvoiceLine)
class InvoiceLineAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'line_number', 'material', 'quantity', 'unit_price', 'line_total')
    list_filter = ('invoice__company', 'invoice__invoice_type', 'material__category')
    search_fields = ('invoice__serial_number', 'material__name_ar', 'material__sku')
    ordering = ('invoice', 'line_number')
    readonly_fields = ('line_total',)
    
    def get_queryset(self, request):
        """Filter invoice lines by user's companies if not superuser"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(invoice__company_id__in=user_companies)