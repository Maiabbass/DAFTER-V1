"""
Accounts models for Daftar (دفتر) - Chart of Accounts

This module contains the Account model for managing
the chart of accounts with hierarchical structure.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import RegexValidator
from core.models import BaseModel, Company


class Account(BaseModel):
    """Account model for chart of accounts with hierarchical structure"""
    
    ACCOUNT_TYPE_CHOICES = [
        ('asset', 'الأصول'),
        ('liability', 'الخصوم'),
        ('equity', 'حقوق الملكية'),
        ('income', 'الإيرادات'),
        ('expense', 'المصروفات'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='accounts'
    )
    
    code = models.CharField(
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^[\d\.]+$',
                message='رمز الحساب يجب أن يحتوي على أرقام ونقاط فقط'
            )
        ],
        verbose_name='رمز الحساب',
        help_text='رمز الحساب الهرمي (مثل: 1.1.01)'
    )
    
    name_ar = models.CharField(
        max_length=200,
        verbose_name='اسم الحساب',
        help_text='اسم الحساب بالعربية'
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='الحساب الرئيسي',
        related_name='children'
    )
    
    is_final = models.BooleanField(
        default=True,
        verbose_name='حساب نهائي',
        help_text='هل يمكن ترحيل قيود محاسبية إلى هذا الحساب؟'
    )
    
    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPE_CHOICES,
        verbose_name='نوع الحساب'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='الوصف'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )
    
    # Balance tracking fields
    balance_debit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='رصيد مدين'
    )
    
    balance_credit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='رصيد دائن'
    )

    class Meta:
        verbose_name = 'حساب'
        verbose_name_plural = 'الحسابات'
        unique_together = ('company', 'code')
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name_ar}"

    @property
    def net_balance(self):
        """Calculate net balance (debit - credit)"""
        return self.balance_debit - self.balance_credit

    @property
    def balance_display(self):
        """Display balance based on account type"""
        net = self.net_balance
        if self.account_type in ['asset', 'expense']:
            # Debit balance accounts
            if net >= 0:
                return f"{net:,.2f} مدين"
            else:
                return f"{abs(net):,.2f} دائن"
        else:
            # Credit balance accounts (liability, equity, income)
            if net <= 0:
                return f"{abs(net):,.2f} دائن"
            else:
                return f"{net:,.2f} مدين"

    def get_children_recursive(self):
        """Get all child accounts recursively"""
        children = list(self.children.all())
        for child in self.children.all():
            children.extend(child.get_children_recursive())
        return children

    def get_level(self):
        """Get the hierarchical level of the account"""
        return len(self.code.split('.'))

    def clean(self):
        """Validate account data"""
        from django.core.exceptions import ValidationError
        
        # Validate that parent account belongs to same company
        if self.parent and self.parent.company != self.company:
            raise ValidationError('الحساب الرئيسي يجب أن ينتمي لنفس الشركة')
        
        # Validate that final accounts cannot have children
        if self.pk and not self.is_final and self.children.exists():
            raise ValidationError('الحساب غير النهائي لا يمكن أن يحتوي على حسابات فرعية')
        
        # Validate account code hierarchy
        if self.parent:
            parent_code = self.parent.code
            # Child accounts should be at a deeper level than parent
            parent_parts = parent_code.split('.')
            child_parts = self.code.split('.')
            
            # Child must have more parts than parent
            if len(child_parts) <= len(parent_parts):
                raise ValidationError(f'رمز الحساب الفرعي يجب أن يكون أكثر تفصيلاً من الحساب الرئيسي: {parent_code}')
            
            # Child's prefix should match parent exactly
            if child_parts[:len(parent_parts)] != parent_parts:
                raise ValidationError(f'رمز الحساب يجب أن يبدأ برمز الحساب الرئيسي: {parent_code}')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def update_balance(self, debit_amount=None, credit_amount=None):
        """Update account balance"""
        if debit_amount is not None:
            self.balance_debit += debit_amount
        if credit_amount is not None:
            self.balance_credit += credit_amount
        self.save()


class DefaultAccount(BaseModel):
    """Default accounts mapping for different transaction types"""
    
    ACCOUNT_USAGE_CHOICES = [
        ('sales_revenue', 'إيرادات المبيعات'),
        ('purchase_expense', 'مصروفات المشتريات'),
        ('accounts_receivable', 'العملاء'),
        ('accounts_payable', 'الموردين'),
        ('cash', 'الصندوق'),
        ('bank', 'البنك'),
        ('sales_tax', 'ضريبة المبيعات'),
        ('purchase_tax', 'ضريبة المشتريات'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='default_accounts'
    )
    
    usage = models.CharField(
        max_length=50,
        choices=ACCOUNT_USAGE_CHOICES,
        verbose_name='الاستخدام'
    )
    
    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        verbose_name='الحساب'
    )

    class Meta:
        verbose_name = 'الحساب الافتراضي'
        verbose_name_plural = 'الحسابات الافتراضية'
        unique_together = ('company', 'usage')

    def __str__(self):
        return f"{self.get_usage_display()} - {self.account}"

    def clean(self):
        """Validate that account belongs to same company"""
        from django.core.exceptions import ValidationError
        if self.account.company != self.company:
            raise ValidationError('الحساب يجب أن ينتمي لنفس الشركة')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)