"""
Core models for Daftar (دفتر) - Multi-Company Accounting Platform

This module contains the foundational models:
- Company: Multi-tenant company model
- UserProfile: Extended user profile with company associations
- Currency: Currency management with conversion rates
- AuditLog: Audit trail for all financial transactions
"""

import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.utils import timezone
from django.conf import settings


class BaseModel(models.Model):
    """Base model with common fields for all models"""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')

    class Meta:
        abstract = True


class Company(BaseModel):
    """Company model for multi-tenant support"""
    name = models.CharField(
        max_length=200,
        verbose_name='اسم الشركة',
        help_text='اسم الشركة أو المؤسسة'
    )
    company_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='رقم الشركة',
        help_text='رقم التسجيل التجاري أو الضريبي'
    )
    code = models.CharField(
        max_length=settings.DAFTAR_SETTINGS['COMPANY_CODE_LENGTH'],
        unique=True,
        validators=[
            MinLengthValidator(2),
            MaxLengthValidator(settings.DAFTAR_SETTINGS['COMPANY_CODE_LENGTH'])
        ],
        verbose_name='رمز الشركة',
        help_text='رمز مختصر للشركة (يستخدم في أرقام الفواتير)'
    )
    currency_default = models.ForeignKey(
        'Currency',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='العملة الافتراضية',
        help_text='العملة الأساسية للشركة'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط',
        help_text='هل الشركة نشطة؟'
    )

    class Meta:
        verbose_name = 'شركة'
        verbose_name_plural = 'الشركات'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        if not self.code:
            # Auto-generate company code
            self.code = self.name[:4].upper() if len(self.name) >= 4 else self.name.upper()
        super().save(*args, **kwargs)


class Currency(BaseModel):
    """Currency model with exchange rates relative to company base currency"""
    name_ar = models.CharField(
        max_length=100,
        verbose_name='اسم العملة',
        help_text='اسم العملة بالعربية'
    )
    code = models.CharField(
        max_length=3,
        unique=True,
        validators=[MinLengthValidator(3), MaxLengthValidator(3)],
        verbose_name='رمز العملة',
        help_text='رمز العملة الدولي (مثل USD, SAR, EUR)'
    )
    symbol = models.CharField(
        max_length=5,
        verbose_name='رمز العملة',
        help_text='رمز العملة ($, ريال, €)'
    )
    rate_to_base = models.DecimalField(
        max_digits=15,
        decimal_places=6,
        default=Decimal('1.000000'),
        verbose_name='معدل التحويل للعملة الأساسية',
        help_text='مقدار العملة الأساسية مقابل وحدة واحدة من هذه العملة'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )

    class Meta:
        verbose_name = 'عملة'
        verbose_name_plural = 'العملات'
        ordering = ['name_ar']

    def __str__(self):
        return f"{self.name_ar} ({self.code})"


class UserProfile(BaseModel):
    """Extended user profile with company associations"""
    ROLE_CHOICES = [
        ('admin', 'مدير'),
        ('user', 'مستخدم'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        verbose_name='المستخدم'
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='user',
        verbose_name='الدور'
    )
    generated_code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        verbose_name='الرمز المولد',
        help_text='رمز مولد تلقائياً للمستخدم'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='رقم الهاتف'
    )
    default_company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='الشركة الافتراضية'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )

    class Meta:
        verbose_name = 'ملف المستخدم'
        verbose_name_plural = 'ملفات المستخدمين'

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.get_role_display()}"

    def save(self, *args, **kwargs):
        if not self.generated_code:
            # Generate unique code
            self.generated_code = f"USER{self.user.id:06d}"
        super().save(*args, **kwargs)


class CompanyUser(BaseModel):
    """Many-to-many relationship between Users and Companies"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='المستخدم'
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )
    joined_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='تاريخ الانضمام'
    )

    class Meta:
        verbose_name = 'مستخدم الشركة'
        verbose_name_plural = 'مستخدمو الشركات'
        unique_together = ('user', 'company')

    def __str__(self):
        return f"{self.user.username} - {self.company.name}"


class AuditLog(BaseModel):
    """Audit log for tracking changes to important models"""
    ACTION_CHOICES = [
        ('create', 'إنشاء'),
        ('update', 'تحديث'),
        ('delete', 'حذف'),
        ('login', 'تسجيل دخول'),
        ('logout', 'تسجيل خروج'),
        ('view', 'عرض'),
        ('export', 'تصدير'),
        ('post', 'ترحيل'),
        ('cancel', 'إلغاء'),
        ('approve', 'موافقة'),
        ('reject', 'رفض'),
    ]

    model_name = models.CharField(
        max_length=100,
        verbose_name='اسم النموذج'
    )
    object_id = models.CharField(
        max_length=100,
        verbose_name='معرف الكائن'
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name='الإجراء'
    )
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='نفذ بواسطة'
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        verbose_name='الوقت'
    )
    changes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='التغييرات'
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        null=True, blank=True
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='عنوان IP'
    )

    class Meta:
        verbose_name = 'سجل المراجعة'
        verbose_name_plural = 'سجلات المراجعة'
        ordering = ['-timestamp']

    def __str__(self):
        action_display = self.get_action_display()
        user_name = self.performed_by.get_full_name() if self.performed_by else 'مجهول'
        return f"{action_display} {self.model_name} بواسطة {user_name}"


class EmailOTP(BaseModel):
    """Email OTP model for authentication"""
    email = models.EmailField(verbose_name='البريد الإلكتروني')
    otp_code = models.CharField(
        max_length=6,
        verbose_name='رمز التحقق'
    )
    is_verified = models.BooleanField(
        default=False,
        verbose_name='تم التحقق'
    )
    expires_at = models.DateTimeField(verbose_name='ينتهي في')
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='المستخدم'
    )

    class Meta:
        verbose_name = 'رمز التحقق بالبريد'
        verbose_name_plural = 'رموز التحقق بالبريد'
        ordering = ['-created_at']

    def __str__(self):
        return f"OTP for {self.email} - {self.otp_code}"

    def is_expired(self):
        """Check if OTP has expired"""
        return timezone.now() > self.expires_at

    def verify(self):
        """Mark OTP as verified"""
        if not self.is_expired():
            self.is_verified = True
            self.save()
            return True
        return False