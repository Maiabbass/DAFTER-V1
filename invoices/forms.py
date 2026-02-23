"""
Forms for Invoice management in Daftar (دفتر)
"""

from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory
from .models import Invoice, InvoiceLine
from accounts.models import Account
from catalog.models import Material
from core.models import Currency


class InvoiceForm(forms.ModelForm):
    """Form for creating and editing invoices"""
    
    class Meta:
        model = Invoice
        fields = [
            'invoice_type', 'account', 'date', 'currency', 'currency_rate',
            'payment_method', 'cash_account', 'discount_type', 'discount_value',
            'tax_amount', 'notes'
        ]
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'invoice_type': forms.Select(attrs={'class': 'form-control'}),
            'account': forms.Select(attrs={'class': 'form-control'}),
            'currency': forms.Select(attrs={'class': 'form-control'}),
            'currency_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.000001',
                'min': '0.000001'
            }),
            'payment_method': forms.Select(attrs={'class': 'form-control'}),
            'cash_account': forms.Select(attrs={'class': 'form-control'}),
            'discount_type': forms.Select(attrs={'class': 'form-control'}),
            'discount_value': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'tax_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company
        
        # Filter accounts by company
        self.fields['account'].queryset = Account.objects.filter(
            company=company,
            is_final=True,
            is_active=True
        ).order_by('code')
        
        # Filter cash accounts by company (only asset accounts for cash)
        self.fields['cash_account'].queryset = Account.objects.filter(
            company=company,
            is_final=True,
            is_active=True,
            account_type='asset'
        ).order_by('code')
        
        # Filter currencies - show all active currencies
        self.fields['currency'].queryset = Currency.objects.filter(
            is_active=True
        ).order_by('name_ar')
        
        # Set default currency to company default
        if company.currency_default:
            self.fields['currency'].initial = company.currency_default
            self.fields['currency_rate'].initial = Decimal('1.000000')
        
        # Add Arabic labels
        self.fields['invoice_type'].label = 'نوع الفاتورة'
        self.fields['account'].label = 'الحساب (عميل/مورد)'
        self.fields['date'].label = 'تاريخ الفاتورة'
        self.fields['currency'].label = 'العملة'
        self.fields['currency_rate'].label = 'سعر الصرف'
        self.fields['payment_method'].label = 'طريقة الدفع'
        self.fields['cash_account'].label = 'حساب النقدية'
        self.fields['discount_type'].label = 'نوع الخصم'
        self.fields['discount_value'].label = 'قيمة الخصم'
        self.fields['tax_amount'].label = 'مبلغ الضريبة'
        self.fields['notes'].label = 'ملاحظات'

    def clean(self):
        cleaned_data = super().clean()
        payment_method = cleaned_data.get('payment_method')
        cash_account = cleaned_data.get('cash_account')
        currency = cleaned_data.get('currency')
        currency_rate = cleaned_data.get('currency_rate')

        # Validate cash account for cash payments
        if payment_method == 'cash' and not cash_account:
            raise ValidationError('حساب النقدية مطلوب عند الدفع نقداً')

        # Validate currency rate
        if currency and currency_rate:
            if currency == self.company.currency_default and currency_rate != Decimal('1.000000'):
                self.add_error('currency_rate', 'سعر الصرف للعملة الأساسية يجب أن يكون 1.000000')
        
        return cleaned_data

    def save(self, commit=True):
        invoice = super().save(commit=False)
        invoice.company = self.company
        
        if commit:
            invoice.save()
        return invoice


class InvoiceLineForm(forms.ModelForm):
    """Form for invoice line items"""
    
    class Meta:
        model = InvoiceLine
        fields = ['material', 'quantity', 'unit_price']
        widgets = {
            'material': forms.Select(attrs={'class': 'form-control material-select'}),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.001',
                'min': '0.001'
            }),
            'unit_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01'
            }),
        }

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter materials by company
        self.fields['material'].queryset = Material.objects.filter(
            company=company,
            is_active=True
        ).order_by('name_ar')
        
        # Add Arabic labels
        self.fields['material'].label = 'الصنف'
        self.fields['quantity'].label = 'الكمية'
        self.fields['unit_price'].label = 'سعر الوحدة'
        self.fields['discount_type'].label = 'نوع الخصم'
        self.fields['discount_value'].label = 'قيمة الخصم'
        self.fields['notes'].label = 'ملاحظات'
        
        # Set material price as default unit price if material is selected
        if self.instance and self.instance.material and self.instance.material.price_default:
            self.fields['unit_price'].initial = self.instance.material.price_default


class InvoiceLineFormSetBase(forms.BaseInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
    
    def _construct_form(self, i, **kwargs):
        form = super()._construct_form(i, **kwargs)
        if self.company:
            # Pass company to each form
            form.fields['material'].queryset = Material.objects.filter(
                company=self.company,
                is_active=True
            ).order_by('name_ar')
        return form

# Create inline formset for invoice lines
InvoiceLineFormSet = inlineformset_factory(
    Invoice,
    InvoiceLine,
    formset=InvoiceLineFormSetBase,
    extra=3,  # Number of empty forms to display
    can_delete=True,
    fields=['material', 'quantity', 'unit_price']
)


class InvoiceSearchForm(forms.Form):
    """Form for searching and filtering invoices"""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث برقم الفاتورة أو اسم العميل/المورد'
        }),
        label='البحث'
    )
    
    invoice_type = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع الأنواع')] + Invoice.INVOICE_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='نوع الفاتورة'
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع الحالات')] + Invoice.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='الحالة'
    )
    
    payment_method = forms.ChoiceField(
        required=False,
        choices=[('', 'جميع طرق الدفع')] + Invoice.PAYMENT_METHOD_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='طريقة الدفع'
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label='من تاريخ'
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        label='إلى تاريخ'
    )
