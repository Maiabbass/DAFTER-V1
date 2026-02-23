"""
Catalog models for Daftar (دفتر) - Materials/Items Management

This module contains models for managing materials/items
that can be used in invoices and inventory tracking.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from core.models import BaseModel, Company, Currency


class Material(BaseModel):
    """Material/Item model for products and services"""
    
    MATERIAL_TYPE_CHOICES = [
        ('product', 'منتج'),
        ('service', 'خدمة'),
        ('raw_material', 'مادة خام'),
        ('finished_good', 'بضاعة تامة'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='materials'
    )
    
    sku = models.CharField(
        max_length=50,
        verbose_name='رقم الصنف',
        help_text='رقم تسلسلي أو باركود للصنف'
    )
    
    barcode = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='الباركود',
        help_text='رقم الباركود للصنف'
    )
    
    name_ar = models.CharField(
        max_length=200,
        verbose_name='اسم الصنف',
        help_text='اسم الصنف بالعربية'
    )
    
    description_ar = models.TextField(
        blank=True,
        verbose_name='وصف الصنف',
        help_text='وصف تفصيلي للصنف'
    )
    
    material_type = models.CharField(
        max_length=20,
        choices=MATERIAL_TYPE_CHOICES,
        default='product',
        verbose_name='نوع الصنف'
    )
    
    unit_of_measure = models.CharField(
        max_length=20,
        default='قطعة',
        verbose_name='وحدة القياس',
        help_text='وحدة قياس الصنف (قطعة، متر، كيلو، إلخ)'
    )
    
    price_default = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='السعر الافتراضي',
        help_text='السعر الافتراضي للصنف'
    )
    
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='العملة',
        help_text='عملة السعر الافتراضي'
    )
    
    cost_price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='سعر التكلفة'
    )
    
    # Inventory tracking fields
    track_inventory = models.BooleanField(
        default=True,
        verbose_name='تتبع المخزون',
        help_text='هل يتم تتبع مخزون هذا الصنف؟'
    )
    
    current_stock = models.DecimalField(
        max_digits=15,
        decimal_places=3,
        default=Decimal('0.000'),
        verbose_name='المخزون الحالي'
    )
    
    minimum_stock = models.DecimalField(
        max_digits=15,
        decimal_places=3,
        default=Decimal('0.000'),
        verbose_name='الحد الأدنى للمخزون'
    )
    
    maximum_stock = models.DecimalField(
        max_digits=15,
        decimal_places=3,
        default=Decimal('0.000'),
        verbose_name='الحد الأقصى للمخزون'
    )
    
    # Categories and classification
    category = models.ForeignKey(
        'MaterialCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='الفئة',
        related_name='materials'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name='ملاحظات'
    )

    class Meta:
        verbose_name = 'صنف'
        verbose_name_plural = 'الأصناف'
        unique_together = ('company', 'sku')
        ordering = ['name_ar']

    def __str__(self):
        return f"{self.sku} - {self.name_ar}"

    @property
    def is_low_stock(self):
        """Check if current stock is below minimum"""
        if self.track_inventory:
            return self.current_stock <= self.minimum_stock
        return False

    @property
    def is_out_of_stock(self):
        """Check if item is out of stock"""
        if self.track_inventory:
            return self.current_stock <= 0
        return False

    def update_stock(self, quantity_change, operation='add'):
        """
        Update stock level
        Args:
            quantity_change: Amount to change (positive number)
            operation: 'add' to increase stock, 'subtract' to decrease
        """
        if not self.track_inventory:
            return
            
        if operation == 'add':
            self.current_stock += quantity_change
        elif operation == 'subtract':
            self.current_stock -= quantity_change
            
        # Don't allow negative stock
        if self.current_stock < 0:
            self.current_stock = Decimal('0.000')
            
        self.save()

    def clean(self):
        """Validate material data"""
        from django.core.exceptions import ValidationError
        
        # Validate currency belongs to same company if specified
        if self.currency and hasattr(self.company, 'currency_default'):
            # For now, we'll allow any currency but could add validation
            pass

        # Validate category belongs to same company
        if self.category and self.category.company != self.company:
            raise ValidationError('فئة الصنف يجب أن تنتمي لنفس الشركة')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class MaterialCategory(BaseModel):
    """Categories for organizing materials"""
    
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='material_categories'
    )
    
    name_ar = models.CharField(
        max_length=100,
        verbose_name='اسم الفئة'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='الوصف'
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='الفئة الرئيسية',
        related_name='children'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )

    class Meta:
        verbose_name = 'فئة الأصناف'
        verbose_name_plural = 'فئات الأصناف'
        unique_together = ('company', 'name_ar')
        ordering = ['name_ar']

    def __str__(self):
        return self.name_ar

    def clean(self):
        """Validate category data"""
        from django.core.exceptions import ValidationError
        
        # Validate that parent category belongs to same company
        if self.parent and self.parent.company != self.company:
            raise ValidationError('الفئة الرئيسية يجب أن تنتمي لنفس الشركة')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class PriceHistory(BaseModel):
    """Track price changes for materials"""
    
    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        verbose_name='الصنف',
        related_name='price_history'
    )
    
    old_price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='السعر السابق'
    )
    
    new_price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='السعر الجديد'
    )
    
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        verbose_name='العملة'
    )
    
    changed_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='غير بواسطة'
    )
    
    reason = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='سبب التغيير'
    )

    class Meta:
        verbose_name = 'تاريخ السعر'
        verbose_name_plural = 'تاريخ الأسعار'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.material.name_ar} - {self.new_price} {self.currency.code}"