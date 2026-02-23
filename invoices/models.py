"""
Invoice models for Daftar (دفتر) - Invoice Management

This module contains models for managing invoices including
sales, purchases, returns, and opening balances.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import BaseModel, Company, Currency
from accounts.models import Account
from catalog.models import Material


class Invoice(BaseModel):
    """Main invoice model for all types of invoices"""
    
    INVOICE_TYPE_CHOICES = [
        ('sale', 'فاتورة مبيعات'),
        ('purchase', 'فاتورة مشتريات'),
        ('sale_return', 'مردود مبيعات'),
        ('purchase_return', 'مردود مشتريات'),
        ('opening_balance', 'رصيد افتتاحي'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'نقد'),
        ('credit', 'آجل'),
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
        related_name='invoices'
    )
    
    serial_number = models.CharField(
        max_length=50,
        verbose_name='رقم الفاتورة',
        help_text='رقم تسلسلي مولد تلقائياً'
    )
    
    invoice_type = models.CharField(
        max_length=20,
        choices=INVOICE_TYPE_CHOICES,
        verbose_name='نوع الفاتورة'
    )
    
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        verbose_name='الحساب',
        help_text='حساب العميل أو المورد',
        related_name='invoices'
    )
    
    date = models.DateField(
        default=timezone.now,
        verbose_name='تاريخ الفاتورة'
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
        help_text='سعر الصرف المحفوظ وقت إنشاء الفاتورة'
    )
    
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='credit',
        verbose_name='طريقة الدفع'
    )
    
    cash_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='حساب النقدية',
        help_text='حساب الصندوق أو البنك (مطلوب في حالة الدفع نقداً)',
        related_name='cash_invoices'
    )
    
    # Invoice totals
    subtotal = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='المجموع الفرعي'
    )
    
    discount_type = models.CharField(
        max_length=10,
        choices=[('percent', 'نسبة مئوية'), ('amount', 'مبلغ ثابت'), ('none', 'بدون خصم')],
        default='none',
        verbose_name='نوع الخصم'
    )
    
    discount_value = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='قيمة الخصم'
    )
    
    discount_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='مبلغ الخصم'
    )
    
    tax_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='مبلغ الضريبة'
    )
    
    total_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='المجموع الإجمالي'
    )
    
    paid_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='المبلغ المدفوع'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='الحالة'
    )
    
    posted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاريخ الترحيل'
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name='ملاحظات'
    )
    
    posted_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='رحل بواسطة',
        related_name='posted_invoices'
    )

    class Meta:
        verbose_name = 'فاتورة'
        verbose_name_plural = 'الفواتير'
        unique_together = ('company', 'serial_number')
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_invoice_type_display()} رقم {self.serial_number}"

    def generate_serial_number(self):
        """Generate unique serial number for the invoice"""
        company_code = self.company.code
        type_code = self.invoice_type.upper()[:4]
        
        # Get the last invoice of this type for this company
        last_invoice = Invoice.objects.filter(
            company=self.company,
            invoice_type=self.invoice_type
        ).order_by('-id').first()
        
        if last_invoice and last_invoice.serial_number:
            try:
                last_number = int(last_invoice.serial_number.split('-')[-1])
                new_number = last_number + 1
            except (ValueError, IndexError):
                new_number = 1
        else:
            new_number = 1
            
        return f"{company_code}-{type_code}-{new_number:06d}"

    @property
    def remaining_amount(self):
        """Calculate remaining unpaid amount"""
        return self.total_amount - self.paid_amount

    @property
    def total_in_base_currency(self):
        """Get total amount in company base currency"""
        return self.total_amount * self.currency_rate

    def calculate_totals(self):
        """Calculate invoice totals based on lines"""
        lines = self.lines.all()
        self.subtotal = sum(line.line_total for line in lines)
        
        # Calculate discount
        if self.discount_type == 'percent':
            self.discount_amount = (self.subtotal * self.discount_value) / 100
        elif self.discount_type == 'amount':
            self.discount_amount = self.discount_value
        else:
            self.discount_amount = Decimal('0.00')
            
        # Calculate total (subtotal - discount + tax)
        self.total_amount = self.subtotal - self.discount_amount + self.tax_amount

    def post_invoice(self, user=None):
        """Post the invoice and create journal entries"""
        if self.status != 'draft':
            return False
            
        # Import here to avoid circular imports
        from journal.services import create_invoice_journal_entry
        
        try:
            journal_entry = create_invoice_journal_entry(self)
            if journal_entry:
                self.status = 'posted'
                self.posted_at = timezone.now()
                self.posted_by = user
                self.save()
                return True
        except Exception:
            pass
            
        return False


class InvoiceLine(BaseModel):
    """Invoice line items"""
    
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        verbose_name='الفاتورة',
        related_name='lines'
    )
    
    line_number = models.PositiveIntegerField(verbose_name='رقم السطر')
    
    material = models.ForeignKey(
        Material,
        on_delete=models.PROTECT,
        verbose_name='الصنف',
        related_name='invoice_lines'
    )
    
    quantity = models.DecimalField(
        max_digits=15,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))],
        verbose_name='الكمية'
    )
    
    unit_price = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='سعر الوحدة'
    )
    
    line_total = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='إجمالي السطر'
    )

    class Meta:
        verbose_name = 'سطر فاتورة'
        verbose_name_plural = 'أسطر الفواتير'
        unique_together = ('invoice', 'line_number')
        ordering = ['line_number']

    def __str__(self):
        return f"{self.invoice.serial_number} - سطر {self.line_number}"

    def save(self, *args, **kwargs):
        self.line_total = self.quantity * self.unit_price
        super().save(*args, **kwargs)