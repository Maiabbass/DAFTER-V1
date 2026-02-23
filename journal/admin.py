"""
Django admin configuration for Journal models
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import JournalEntry, JournalEntryLine


class JournalEntryLineInline(admin.TabularInline):
    model = JournalEntryLine
    extra = 2
    fields = ('line_number', 'account', 'debit', 'credit', 'description')


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('journal_number', 'date', 'narration_short', 'total_debit', 'total_credit', 'balance_status', 'is_posted', 'company')
    list_filter = ('is_posted', 'company', 'date', 'created_at')
    search_fields = ('journal_number', 'narration', 'source_model', 'source_id')
    ordering = ('-date', '-created_at')
    readonly_fields = ('journal_number', 'total_debit', 'total_credit', 'balance_difference', 'posted_at', 'created_at', 'updated_at')
    inlines = [JournalEntryLineInline]
    
    fieldsets = (
        ('معلومات القيد', {
            'fields': ('company', 'journal_number', 'date', 'narration')
        }),
        ('العملة', {
            'fields': ('currency', 'currency_rate')
        }),
        ('الأرصدة', {
            'fields': ('total_debit', 'total_credit', 'balance_difference'),
            'classes': ('collapse',)
        }),
        ('المصدر', {
            'fields': ('source_model', 'source_id'),
            'classes': ('collapse',)
        }),
        ('الحالة', {
            'fields': ('is_posted', 'posted_at')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def narration_short(self, obj):
        """Display shortened narration"""
        return obj.narration[:50] + '...' if len(obj.narration) > 50 else obj.narration
    narration_short.short_description = 'البيان'
    
    def balance_status(self, obj):
        """Display balance status with color coding"""
        if obj.is_balanced():
            return format_html('<span style="color: green; font-weight: bold;">متوازن</span>')
        else:
            diff = obj.balance_difference
            return format_html(
                '<span style="color: red; font-weight: bold;">غير متوازن ({:,.2f})</span>',
                diff
            )
    balance_status.short_description = 'حالة التوازن'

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


@admin.register(JournalEntryLine)
class JournalEntryLineAdmin(admin.ModelAdmin):
    list_display = ('journal', 'line_number', 'account', 'debit', 'credit', 'debit_base', 'credit_base')
    list_filter = ('journal__company', 'account__account_type', 'journal__date')
    search_fields = ('journal__journal_number', 'account__name_ar', 'account__code', 'description')
    ordering = ('journal', 'line_number')
    readonly_fields = ('debit_base', 'credit_base', 'created_at', 'updated_at')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(journal__company_id__in=user_companies)