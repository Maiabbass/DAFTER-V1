"""
Django admin configuration for Catalog models
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Material, MaterialCategory, PriceHistory


class PriceHistoryInline(admin.TabularInline):
    model = PriceHistory
    extra = 0
    readonly_fields = ('old_price', 'changed_by', 'created_at')
    fields = ('new_price', 'currency', 'reason', 'changed_by', 'created_at')
    
    def has_add_permission(self, request, obj):
        return False  # Price history is auto-created


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name_ar', 'material_type', 'price_default', 'currency', 'current_stock', 'stock_status', 'company', 'is_active')
    list_filter = ('material_type', 'is_active', 'track_inventory', 'company', 'category', 'created_at')
    search_fields = ('sku', 'barcode', 'name_ar', 'description_ar')
    ordering = ('company', 'name_ar')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [PriceHistoryInline]
    
    fieldsets = (
        ('معلومات أساسية', {
            'fields': ('company', 'sku', 'barcode', 'name_ar', 'material_type')
        }),
        ('الوصف والفئة', {
            'fields': ('description_ar', 'category', 'unit_of_measure')
        }),
        ('الأسعار', {
            'fields': ('price_default', 'currency', 'cost_price')
        }),
        ('إدارة المخزون', {
            'fields': ('track_inventory', 'current_stock', 'minimum_stock', 'maximum_stock'),
            'classes': ('collapse',)
        }),
        ('إضافي', {
            'fields': ('notes', 'is_active')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def stock_status(self, obj):
        """Display stock status with color coding"""
        if not obj.track_inventory:
            return format_html('<span style="color: gray;">غير متتبع</span>')
        
        if obj.is_out_of_stock:
            return format_html('<span style="color: red; font-weight: bold;">نفد المخزون</span>')
        elif obj.is_low_stock:
            return format_html('<span style="color: orange; font-weight: bold;">مخزون منخفض</span>')
        else:
            return format_html('<span style="color: green;">طبيعي</span>')
    stock_status.short_description = 'حالة المخزون'
    
    def get_queryset(self, request):
        """Filter materials by user's companies if not superuser"""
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
        """Filter related fields based on user permissions"""
        if db_field.name == "category":
            # Filter categories by same company
            if hasattr(request, '_obj_') and request._obj_:
                kwargs["queryset"] = MaterialCategory.objects.filter(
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
    
    def save_model(self, request, obj, form, change):
        """Track price changes when saving"""
        if change and 'price_default' in form.changed_data:
            # Get old price
            old_obj = Material.objects.get(pk=obj.pk)
            old_price = old_obj.price_default
            
            # Save the object first
            super().save_model(request, obj, form, change)
            
            # Create price history record if price changed
            if old_price != obj.price_default and obj.price_default:
                PriceHistory.objects.create(
                    material=obj,
                    old_price=old_price,
                    new_price=obj.price_default,
                    currency=obj.currency,
                    changed_by=request.user,
                    reason='تغيير من لوحة الإدارة'
                )
        else:
            super().save_model(request, obj, form, change)


@admin.register(MaterialCategory)
class MaterialCategoryAdmin(admin.ModelAdmin):
    list_display = ('name_ar', 'parent', 'company', 'material_count', 'is_active')
    list_filter = ('is_active', 'company', 'created_at')
    search_fields = ('name_ar', 'description')
    ordering = ('company', 'name_ar')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('معلومات الفئة', {
            'fields': ('company', 'name_ar', 'parent')
        }),
        ('الوصف', {
            'fields': ('description',)
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def material_count(self, obj):
        """Display number of materials in this category"""
        count = obj.materials.filter(is_active=True).count()
        return f"{count} صنف"
    material_count.short_description = 'عدد الأصناف'
    
    def get_queryset(self, request):
        """Filter categories by user's companies if not superuser"""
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
        """Filter related fields based on user permissions"""
        if db_field.name == "parent":
            # Filter parent categories by same company
            if hasattr(request, '_obj_') and request._obj_:
                kwargs["queryset"] = MaterialCategory.objects.filter(
                    company=request._obj_.company,
                    is_active=True
                ).exclude(pk=request._obj_.pk if request._obj_.pk else None)
        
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


@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('material', 'old_price', 'new_price', 'currency', 'changed_by', 'created_at')
    list_filter = ('currency', 'created_at', 'material__company')
    search_fields = ('material__name_ar', 'material__sku', 'reason')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('تغيير السعر', {
            'fields': ('material', 'old_price', 'new_price', 'currency')
        }),
        ('معلومات التغيير', {
            'fields': ('changed_by', 'reason')
        }),
        ('التوقيت', {
            'fields': ('created_at', 'updated_at')
        })
    )
    
    def get_queryset(self, request):
        """Filter price history by user's companies if not superuser"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        # Get user's companies
        from core.models import CompanyUser
        user_companies = CompanyUser.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('company_id', flat=True)
        
        return qs.filter(material__company_id__in=user_companies)
    
    def has_add_permission(self, request):
        return False  # Price history is auto-created
    
    def has_change_permission(self, request, obj=None):
        return False  # Price history should not be modified
    
    def has_delete_permission(self, request, obj=None):
        return False  # Price history should not be deleted