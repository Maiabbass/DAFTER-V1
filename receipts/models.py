"""
Receipt Models for Daftar (دفتر) 
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import BaseModel, Company, Currency
from accounts.models import Account


class Receipt(BaseModel):
    """Receipt model for cash receipts and payments"""
    
    RECEIPT_TYPE_CHOICES = [
        ('payment', 'تحصيل من عميل'),
        ('expense', 'دفع لمورد'),
        ('general', 'إيصال عام'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'مسودة'),
        ('posted', 'مرحل'),
        ('cancelled', 'ملغي'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='receipts'
    )
    
    serial_number = models.CharField(
        max_length=50,
        verbose_name='رقم الإيصال',
        help_text='رقم تسلسلي مولد تلقائياً'
    )
    
    receipt_type = models.CharField(
        max_length=20,
        choices=RECEIPT_TYPE_CHOICES,
        verbose_name='نوع الإيصال'
    )
    
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        verbose_name='الحساب',
        related_name='receipts',
        help_text='حساب العميل/المورد'
    )
    
    invoice = models.ForeignKey(
        'invoices.Invoice',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='الفاتورة المرتبطة',
        related_name='receipts',
        help_text='الفاتورة التي يتم دفعها (اختياري)'
    )
    
    date = models.DateField(
        default=timezone.now,
        verbose_name='تاريخ الإيصال'
    )
    
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='المبلغ'
    )
    
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        verbose_name='العملة'
    )
    
    currency_rate = models.DecimalField(
        max_digits=15,
        decimal_places=6,
        default=Decimal('1.000000'),
        verbose_name='سعر صرف العملة',
        help_text='سعر الصرف المحفوظ وقت إنشاء الإيصال'
    )
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'نقدي'),
        ('bank', 'تحويل بنكي'),
        ('check', 'شيك'),
        ('credit', 'آجل'),
        ('other', 'أخرى'),
    ]
    
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cash',
        verbose_name='طريقة الدفع'
    )
    
    cash_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='حساب النقدية/البنك',
        related_name='receipt_cash_transactions',
        help_text='حساب الصندوق أو البنك (مطلوب في حالة الدفع نقداً أو بنكياً)'
    )
    
    reference_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='الرقم المرجعي',
        help_text='رقم الشيك، الحوالة، أو المرجع'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='الحالة'
    )
    
    amount_in_base = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='المبلغ بالعملة الأساسية',
        help_text='المبلغ محسوب بالعملة الأساسية للشركة'
    )
    
    posted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاريخ الترحيل'
    )
    
    posted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='رحل بواسطة',
        related_name='posted_receipts'
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name='ملاحظات'
    )
    
    class Meta:
        verbose_name = 'إيصال'
        verbose_name_plural = 'الإيصالات'
        unique_together = ('company', 'serial_number')
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_receipt_type_display()} رقم {self.serial_number}"

    def save(self, *args, **kwargs):
        # Generate serial number if not provided
        if not self.serial_number:
            self.serial_number = self.generate_serial_number()
            
        # Update currency rate if not provided
        if self.currency_rate == Decimal('1.000000') and self.currency:
            self.currency_rate = self.currency.rate_to_base
            
        # Calculate amount in base currency
        self.amount_in_base = self.amount * self.currency_rate
            
        super().save(*args, **kwargs)

    def generate_serial_number(self):
        """Generate unique serial number"""
        company_code = self.company.code
        
        # Type codes based on receipt type
        type_codes = {
            'payment': 'RCP',  # Receipt from customer
            'expense': 'PAY',  # Payment to supplier  
            'general': 'GEN'   # General receipt
        }
        type_code = type_codes.get(self.receipt_type, 'RCP')
        
        # Get the last receipt of this type for this company
        last_receipt = Receipt.objects.filter(
            company=self.company,
            receipt_type=self.receipt_type
        ).order_by('-id').first()
        
        if last_receipt and last_receipt.serial_number:
            try:
                last_number = int(last_receipt.serial_number.split('-')[-1])
                new_number = last_number + 1
            except (ValueError, IndexError):
                new_number = 1
        else:
            new_number = 1
            
        return f"{company_code}-{type_code}-{new_number:06d}"

    def post_receipt(self, user=None):
        """Post the receipt and create journal entries"""
        if self.status != 'draft':
            return False
            
        # Import here to avoid circular imports
        from journal.services import create_receipt_journal_entry
        
        try:
            journal_entry = create_receipt_journal_entry(self)
            if journal_entry:
                self.status = 'posted'
                self.posted_at = timezone.now()
                self.posted_by = user
                self.save()
                return True
        except Exception:
            pass
            
        return False


class PaymentMethod(BaseModel):
    """Payment methods for receipts"""
    
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='payment_methods'
    )
    
    name_ar = models.CharField(
        max_length=100,
        verbose_name='اسم طريقة الدفع'
    )
    
    code = models.CharField(
        max_length=20,
        verbose_name='رمز طريقة الدفع'
    )
    
    is_cash = models.BooleanField(
        default=False,
        verbose_name='طريقة دفع نقدي',
        help_text='هل تتطلب هذه الطريقة حساب نقدية؟'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='وصف طريقة الدفع'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='نشط'
    )

    class Meta:
        verbose_name = 'طريقة دفع'
        verbose_name_plural = 'طرق الدفع'
        unique_together = ('company', 'code')

    def __str__(self):
        return self.name_ar