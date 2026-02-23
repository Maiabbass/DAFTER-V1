from django import forms
from django.core.exceptions import ValidationError
from decimal import Decimal
from .models import Receipt, PaymentMethod
from core.models import Currency
from accounts.models import Account
from invoices.models import Invoice


class ReceiptForm(forms.ModelForm):
    """Form for creating and editing receipts"""
    
    class Meta:
        model = Receipt
        fields = [
            'receipt_type', 'account', 'invoice', 'date', 'amount', 
            'currency', 'currency_rate', 'payment_method', 'cash_account',
            'reference_number', 'notes'
        ]
        widgets = {
            'receipt_type': forms.Select(attrs={'class': 'form-select'}),
            'account': forms.Select(attrs={'class': 'form-select'}),
            'invoice': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'currency': forms.Select(attrs={'class': 'form-select'}),
            'currency_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.000001',
                'min': '0'
            }),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'cash_account': forms.Select(attrs={'class': 'form-select'}),
            'reference_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'رقم الشيك أو الحوالة (اختياري)'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'ملاحظات إضافية'
            })
        }
    
    def __init__(self, company, *args, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)
        
        # Set label translations
        self.fields['receipt_type'].label = 'نوع الإيصال'
        self.fields['account'].label = 'الحساب'
        self.fields['invoice'].label = 'الفاتورة (اختياري)'
        self.fields['date'].label = 'التاريخ'
        self.fields['amount'].label = 'المبلغ'
        self.fields['currency'].label = 'العملة'
        self.fields['currency_rate'].label = 'سعر الصرف'
        self.fields['payment_method'].label = 'طريقة الدفع'
        self.fields['cash_account'].label = 'حساب النقدية'
        self.fields['reference_number'].label = 'الرقم المرجعي'
        self.fields['notes'].label = 'الملاحظات'
        
        # Filter querysets by company
        self.fields['account'].queryset = Account.objects.filter(
            company=company,
            is_active=True,
            is_final=True
        ).order_by('code')
        
        self.fields['invoice'].queryset = Invoice.objects.filter(
            company=company,
            status='posted'
        ).order_by('-date')
        self.fields['invoice'].required = False
        
        self.fields['currency'].queryset = Currency.objects.filter(
            is_active=True
        ).order_by('name_ar')
        
        # Set default currency
        if not self.instance.pk and company.currency_default:
            self.fields['currency'].initial = company.currency_default
            self.fields['currency_rate'].initial = 1.000000
        
        # Filter cash accounts (only cash/bank accounts)
        cash_account_types = ['cash', 'bank', 'current_assets']
        self.fields['cash_account'].queryset = Account.objects.filter(
            company=company,
            is_active=True,
            is_final=True,
            account_type__in=cash_account_types
        ).order_by('code')
        
        # Make cash account required only for cash payments
        self.fields['cash_account'].required = False
        
        # Set help texts
        self.fields['currency_rate'].help_text = 'سعر تحويل العملة إلى العملة الأساسية'
        self.fields['invoice'].help_text = 'اختر الفاتورة إذا كان الإيصال مرتبط بفاتورة معينة'
    
    def clean(self):
        cleaned_data = super().clean()
        payment_method = cleaned_data.get('payment_method')
        cash_account = cleaned_data.get('cash_account')
        amount = cleaned_data.get('amount')
        invoice = cleaned_data.get('invoice')
        receipt_type = cleaned_data.get('receipt_type')
        
        # Validate cash account for cash payments
        if payment_method in ['cash', 'bank'] and not cash_account:
            raise ValidationError({
                'cash_account': 'حساب النقدية مطلوب للدفع النقدي والبنكي'
            })
        
        # Validate amount
        if amount and amount <= 0:
            raise ValidationError({
                'amount': 'يجب أن يكون المبلغ أكبر من الصفر'
            })
        
        # Validate invoice receipt amount
        if invoice and amount and receipt_type == 'payment':
            if amount > invoice.remaining_amount:
                raise ValidationError({
                    'amount': f'المبلغ يتجاوز المبلغ المستحق للفاتورة: {invoice.remaining_amount}'
                })
        
        return cleaned_data


class ReceiptSearchForm(forms.Form):
    """Form for searching and filtering receipts"""
    
    RECEIPT_TYPE_CHOICES = [
        ('', 'جميع الأنواع'),
    ] + Receipt.RECEIPT_TYPE_CHOICES
    
    STATUS_CHOICES = [
        ('', 'جميع الحالات'),
    ] + Receipt.STATUS_CHOICES
    
    PAYMENT_METHOD_CHOICES = [
        ('', 'جميع الطرق'),
        ('cash', 'نقدي'),
        ('bank', 'تحويل بنكي'),
        ('check', 'شيك'),
        ('credit', 'آجل'),
        ('other', 'أخرى'),
    ]
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث في الرقم، الحساب، أو الملاحظات'
        }),
        label='البحث'
    )
    
    receipt_type = forms.ChoiceField(
        required=False,
        choices=RECEIPT_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='نوع الإيصال'
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='الحالة'
    )
    
    payment_method = forms.ChoiceField(
        required=False,
        choices=PAYMENT_METHOD_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='طريقة الدفع'
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='من تاريخ'
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='إلى تاريخ'
    )
    
    account = forms.ModelChoiceField(
        required=False,
        queryset=Account.objects.none(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='الحساب'
    )
    
    def __init__(self, company=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if company:
            # Filter accounts by company
            self.fields['account'].queryset = Account.objects.filter(
                company=company,
                is_active=True,
                is_final=True
            ).order_by('code')
