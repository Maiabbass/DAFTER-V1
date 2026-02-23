"""
Forms for Financial Reports in Daftar (دفتر)
"""

from django import forms
from django.utils import timezone
from accounts.models import Account


class BaseReportForm(forms.Form):
    """Base form for all financial reports"""
    
    def __init__(self, company=None, *args, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)


class TrialBalanceForm(BaseReportForm):
    """Form for Trial Balance report parameters"""
    
    as_of_date = forms.DateField(
        label='كما في تاريخ',
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text='التاريخ الذي سيتم حساب الأرصدة كما في تاريخه'
    )
    
    include_zero_balances = forms.BooleanField(
        label='إظهار الحسابات ذات الرصيد صفر',
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    account_type = forms.ChoiceField(
        label='نوع الحساب',
        required=False,
        choices=[
            ('', 'جميع أنواع الحسابات'),
            ('current_assets', 'أصول متداولة'),
            ('fixed_assets', 'أصول ثابتة'),
            ('current_liabilities', 'خصوم متداولة'),
            ('long_term_liabilities', 'خصوم طويلة الأجل'),
            ('equity', 'حقوق الملكية'),
            ('income', 'إيرادات'),
            ('expense', 'مصروفات'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class ProfitLossForm(BaseReportForm):
    """Form for Profit & Loss statement parameters"""
    
    PERIOD_CHOICES = [
        ('custom', 'فترة مخصصة'),
        ('current_month', 'الشهر الحالي'),
        ('last_month', 'الشهر الماضي'),
        ('current_quarter', 'الربع الحالي'),
        ('current_year', 'السنة الحالية'),
        ('last_year', 'السنة الماضية'),
    ]
    
    period_type = forms.ChoiceField(
        label='نوع الفترة',
        choices=PERIOD_CHOICES,
        initial='current_month',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'onchange': 'toggleDateFields()'
        })
    )
    
    from_date = forms.DateField(
        label='من تاريخ',
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    to_date = forms.DateField(
        label='إلى تاريخ',
        required=False,
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    comparison_period = forms.BooleanField(
        label='مقارنة مع الفترة السابقة',
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        period_type = cleaned_data.get('period_type')
        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')
        
        if period_type == 'custom':
            if not from_date or not to_date:
                raise forms.ValidationError('يجب تحديد تاريخ البداية والنهاية للفترة المخصصة')
            
            if from_date > to_date:
                raise forms.ValidationError('تاريخ البداية يجب أن يكون قبل تاريخ النهاية')
        
        return cleaned_data


class BalanceSheetForm(BaseReportForm):
    """Form for Balance Sheet parameters"""
    
    as_of_date = forms.DateField(
        label='كما في تاريخ',
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text='التاريخ الذي سيتم إعداد الميزانية كما في تاريخه'
    )
    
    comparison_date = forms.DateField(
        label='تاريخ المقارنة',
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        help_text='تاريخ اختياري لمقارنة الميزانية (العام الماضي مثلاً)'
    )
    
    include_zero_balances = forms.BooleanField(
        label='إظهار الحسابات ذات الرصيد صفر',
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    group_by_type = forms.BooleanField(
        label='تجميع حسب نوع الحساب',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


class CashFlowForm(BaseReportForm):
    """Form for Cash Flow Statement parameters"""
    
    PERIOD_CHOICES = [
        ('custom', 'فترة مخصصة'),
        ('current_month', 'الشهر الحالي'),
        ('last_month', 'الشهر الماضي'),
        ('current_quarter', 'الربع الحالي'),
        ('current_year', 'السنة الحالية'),
    ]
    
    period_type = forms.ChoiceField(
        label='نوع الفترة',
        choices=PERIOD_CHOICES,
        initial='current_month',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'onchange': 'toggleDateFields()'
        })
    )
    
    from_date = forms.DateField(
        label='من تاريخ',
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    to_date = forms.DateField(
        label='إلى تاريخ',
        required=False,
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    method = forms.ChoiceField(
        label='طريقة التقرير',
        choices=[
            ('direct', 'الطريقة المباشرة'),
            ('indirect', 'الطريقة غير المباشرة')
        ],
        initial='direct',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        period_type = cleaned_data.get('period_type')
        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')
        
        if period_type == 'custom':
            if not from_date or not to_date:
                raise forms.ValidationError('يجب تحديد تاريخ البداية والنهاية للفترة المخصصة')
            
            if from_date > to_date:
                raise forms.ValidationError('تاريخ البداية يجب أن يكون قبل تاريخ النهاية')
        
        return cleaned_data


class AccountStatementForm(BaseReportForm):
    """Form for individual account statement"""
    
    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        label='الحساب',
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='اختر الحساب المراد إظهار كشفه'
    )
    
    from_date = forms.DateField(
        label='من تاريخ',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    to_date = forms.DateField(
        label='إلى تاريخ',
        initial=timezone.now().date,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    include_opening_balance = forms.BooleanField(
        label='إظهار الرصيد الافتتاحي',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def __init__(self, company=None, *args, **kwargs):
        super().__init__(company, *args, **kwargs)
        
        if company:
            self.fields['account'].queryset = Account.objects.filter(
                company=company,
                is_active=True,
                is_final=True
            ).order_by('code')
    
    def clean(self):
        cleaned_data = super().clean()
        from_date = cleaned_data.get('from_date')
        to_date = cleaned_data.get('to_date')
        
        if from_date and to_date and from_date > to_date:
            raise forms.ValidationError('تاريخ البداية يجب أن يكون قبل تاريخ النهاية')
        
        return cleaned_data


class ReportExportForm(forms.Form):
    """Form for exporting reports to different formats"""
    
    EXPORT_FORMAT_CHOICES = [
        ('excel', 'Excel (.xlsx)'),
        ('pdf', 'PDF (.pdf)'),
        ('csv', 'CSV (.csv)'),
    ]
    
    export_format = forms.ChoiceField(
        label='صيغة التصدير',
        choices=EXPORT_FORMAT_CHOICES,
        initial='excel',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    include_details = forms.BooleanField(
        label='تضمين التفاصيل',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    include_zero_amounts = forms.BooleanField(
        label='تضمين المبالغ الصفرية',
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
