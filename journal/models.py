"""
Journal models for Daftar (دفتر) - Journal Entries Management

This module contains models for managing journal entries and their lines.
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from core.models import BaseModel, Company, Currency
from accounts.models import Account


class JournalEntry(BaseModel):
    """Journal entry model for double-entry bookkeeping"""

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        verbose_name='الشركة',
        related_name='journal_entries'
    )
    
    journal_number = models.CharField(
        max_length=50,
        verbose_name='رقم القيد',
        help_text='رقم تسلسلي مولد تلقائياً'
    )
    
    date = models.DateField(
        default=timezone.now,
        verbose_name='تاريخ القيد'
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
        help_text='سعر الصرف المحفوظ وقت إنشاء القيد'
    )
    
    narration = models.TextField(
        verbose_name='البيان',
        help_text='شرح مختصر للقيد'
    )
    
    # Totals for validation
    total_debit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='إجمالي المدين'
    )
    
    total_credit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='إجمالي الدائن'
    )
    
    # Status and workflow
    is_posted = models.BooleanField(
        default=False,
        verbose_name='مرحل',
        help_text='هل تم ترحيل القيد نهائياً؟'
    )
    
    posted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاريخ الترحيل'
    )
    
    posted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='رحل بواسطة',
        related_name='posted_journal_entries'
    )
    
    # Source tracking
    source_model = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='المصدر',
        help_text='نوع المستند المصدر (فاتورة، إيصال، إلخ)'
    )
    
    source_id = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='رقم المصدر',
        help_text='رقم المستند المصدر'
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='أنشئ بواسطة',
        related_name='created_journal_entries'
    )

    class Meta:
        verbose_name = 'قيد يومية'
        verbose_name_plural = 'قيود اليومية'
        unique_together = ('company', 'journal_number')
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"قيد رقم {self.journal_number}"

    def save(self, *args, **kwargs):
        # Generate journal number if not provided
        if not self.journal_number:
            self.journal_number = self.generate_journal_number()
            
        # Update currency rate if not provided
        if self.currency_rate == Decimal('1.000000') and self.currency:
            self.currency_rate = self.currency.rate_to_base
            
        # Calculate totals from lines
        self.calculate_totals()
            
        super().save(*args, **kwargs)

    def generate_journal_number(self):
        """Generate unique journal number"""
        company_code = self.company.code
        
        # Get the last journal entry for this company
        last_entry = JournalEntry.objects.filter(
            company=self.company
        ).order_by('-id').first()
        
        if last_entry and last_entry.journal_number:
            try:
                last_number = int(last_entry.journal_number.split('-')[-1])
                new_number = last_number + 1
            except (ValueError, IndexError):
                new_number = 1
        else:
            new_number = 1
            
        return f"{company_code}-JRN-{new_number:06d}"

    def calculate_totals(self):
        """Calculate total debit and credit from lines"""
        lines = self.lines.all()
        self.total_debit = sum(line.debit for line in lines)
        self.total_credit = sum(line.credit for line in lines)

    def is_balanced(self):
        """Check if journal entry is balanced (debit = credit)"""
        return self.total_debit == self.total_credit

    @property
    def balance_difference(self):
        """Get the difference between debit and credit"""
        return self.total_debit - self.total_credit

    @property
    def total_in_base_currency(self):
        """Get total amount in company base currency"""
        return self.total_debit * self.currency_rate

    def post_entry(self, user=None):
        """Post the journal entry and update account balances"""
        if self.is_posted:
            return False
            
        if not self.is_balanced():
            raise ValidationError('لا يمكن ترحيل قيد غير متوازن')
            
        # Update account balances
        for line in self.lines.all():
            if line.debit > 0:
                line.account.update_balance(debit_amount=line.debit)
            if line.credit > 0:
                line.account.update_balance(credit_amount=line.credit)
        
        self.is_posted = True
        self.posted_at = timezone.now()
        self.posted_by = user
        self.save()
        return True

    def clean(self):
        """Validate journal entry data"""
        # Check if entry is balanced (only if it has lines)
        if self.pk and self.lines.exists() and not self.is_balanced():
            raise ValidationError('القيد غير متوازن: إجمالي المدين لا يساوي إجمالي الدائن')

    def delete(self, *args, **kwargs):
        """Prevent deletion of posted entries"""
        if self.is_posted:
            raise ValidationError('لا يمكن حذف قيد مرحل')
        super().delete(*args, **kwargs)


class JournalEntryLine(BaseModel):
    """Journal entry line items"""

    journal = models.ForeignKey(
        JournalEntry,
        on_delete=models.CASCADE,
        verbose_name='القيد',
        related_name='lines'
    )
    
    line_number = models.PositiveIntegerField(
        verbose_name='رقم السطر'
    )
    
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        verbose_name='الحساب',
        related_name='journal_lines'
    )
    
    debit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='مدين'
    )
    
    credit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='دائن'
    )
    
    description = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='الوصف',
        help_text='وصف إضافي للسطر'
    )
    
    # Base currency amounts (calculated automatically)
    debit_base = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='مدين (عملة أساسية)'
    )
    
    credit_base = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='دائن (عملة أساسية)'
    )

    class Meta:
        verbose_name = 'سطر قيد'
        verbose_name_plural = 'أسطر القيود'
        unique_together = ('journal', 'line_number')
        ordering = ['line_number']

    def __str__(self):
        account_name = self.account.name_ar
        if self.debit > 0:
            return f"{account_name} - مدين {self.debit}"
        else:
            return f"{account_name} - دائن {self.credit}"

    def save(self, *args, **kwargs):
        # Calculate base currency amounts
        if self.journal.currency_rate:
            self.debit_base = self.debit * self.journal.currency_rate
            self.credit_base = self.credit * self.journal.currency_rate
            
        super().save(*args, **kwargs)
        
        # Update journal totals
        if self.journal_id:
            self.journal.calculate_totals()
            self.journal.save()

    def clean(self):
        """Validate journal line data"""
        # Validate account belongs to same company
        if self.account.company != self.journal.company:
            raise ValidationError('الحساب يجب أن ينتمي لنفس الشركة')
            
        # Validate that either debit or credit is entered, but not both
        if self.debit > 0 and self.credit > 0:
            raise ValidationError('لا يمكن إدخال مبلغ في المدين والدائن معاً')
            
        # Validate that at least one amount is entered
        if self.debit == 0 and self.credit == 0:
            raise ValidationError('يجب إدخال مبلغ في المدين أو الدائن')
            
        # Validate account is final (can accept postings)
        if not self.account.is_final:
            raise ValidationError('لا يمكن الترحيل إلى حساب غير نهائي')

    def delete(self, *args, **kwargs):
        """Prevent deletion if journal is posted"""
        if self.journal.is_posted:
            raise ValidationError('لا يمكن حذف سطر من قيد مرحل')
        super().delete(*args, **kwargs)