"""
Django admin configuration for Core models
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from .models import Company, UserProfile, Currency, CompanyUser, AuditLog, EmailOTP


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'company_number', 'currency_default', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at', 'currency_default')
    search_fields = ('name', 'code', 'company_number')
    ordering = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات أساسية', {
            'fields': ('name', 'code', 'company_number')
        }),
        ('الإعدادات', {
            'fields': ('currency_default', 'is_active')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ('name_ar', 'code', 'symbol', 'rate_to_base', 'is_active')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name_ar', 'code')
    ordering = ('name_ar',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات العملة', {
            'fields': ('name_ar', 'code', 'symbol')
        }),
        ('سعر الصرف', {
            'fields': ('rate_to_base',)
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'generated_code', 'default_company', 'is_active')
    list_filter = ('role', 'is_active', 'created_at', 'default_company')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name', 'generated_code')
    ordering = ('user__username',)
    readonly_fields = ('generated_code', 'created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات المستخدم', {
            'fields': ('user', 'role', 'generated_code')
        }),
        ('معلومات إضافية', {
            'fields': ('phone', 'default_company')
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(CompanyUser)
class CompanyUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'is_active', 'joined_at')
    list_filter = ('is_active', 'joined_at', 'company')
    search_fields = ('user__username', 'user__email', 'company__name')
    ordering = ('-joined_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('العضوية', {
            'fields': ('user', 'company', 'is_active')
        }),
        ('التوقيت', {
            'fields': ('joined_at', 'created_at', 'updated_at')
        })
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'model_name', 'action', 'performed_by', 'company', 'ip_address')
    list_filter = ('action', 'model_name', 'timestamp', 'company')
    search_fields = ('model_name', 'object_id', 'performed_by__username')
    ordering = ('-timestamp',)
    readonly_fields = ('created_at', 'updated_at')
    
    # Make most fields readonly since this is audit data
    readonly_fields = ('model_name', 'object_id', 'action', 'performed_by', 
                      'timestamp', 'changes', 'company', 'ip_address')
    
    def has_add_permission(self, request):
        return False  # Audit logs should not be manually created
    
    def has_delete_permission(self, request, obj=None):
        return False  # Audit logs should not be deleted
    
    def has_change_permission(self, request, obj=None):
        return False  # Audit logs should not be modified

    fieldsets = (
        ('معلومات الحدث', {
            'fields': ('timestamp', 'model_name', 'object_id', 'action')
        }),
        ('معلومات المستخدم', {
            'fields': ('performed_by', 'ip_address')
        }),
        ('السياق', {
            'fields': ('company',)
        }),
        ('التغييرات', {
            'fields': ('changes',),
            'classes': ('collapse',)
        })
    )


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ('email', 'otp_code', 'is_verified', 'expires_at', 'created_at')
    list_filter = ('is_verified', 'expires_at', 'created_at')
    search_fields = ('email', 'user__username')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات OTP', {
            'fields': ('email', 'otp_code', 'user')
        }),
        ('الحالة', {
            'fields': ('is_verified', 'expires_at')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at')
        })
    )

    def has_change_permission(self, request, obj=None):
        # Only allow viewing, not editing
        return False


# Extend the default UserAdmin to show related UserProfile
class CustomUserAdmin(UserAdmin):
    def get_inline_instances(self, request, obj=None):
        inlines = super().get_inline_instances(request, obj)
        if obj:
            # Add UserProfile inline for existing users
            class UserProfileInline(admin.StackedInline):
                model = UserProfile
                extra = 0
                fields = ('role', 'phone', 'default_company', 'is_active')
            
            inlines.append(UserProfileInline(self.model, self.admin_site))
        return inlines


# Re-register User admin with our custom admin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)