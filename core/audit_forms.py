"""
Forms for Audit Log System in Daftar (دفتر)
"""

from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from .models import AuditLog


class AuditLogFilterForm(forms.Form):
    """Form for filtering audit logs"""
    
    ACTION_CHOICES = [
        ('', 'جميع الإجراءات'),
        ('create', 'إنشاء'),
        ('update', 'تحديث'), 
        ('delete', 'حذف'),
        ('login', 'تسجيل دخول'),
        ('logout', 'تسجيل خروج'),
        ('view', 'عرض'),
        ('export', 'تصدير'),
        ('post', 'ترحيل'),
        ('cancel', 'إلغاء'),
    ]
    
    MODEL_CHOICES = [
        ('', 'جميع النماذج'),
        ('Invoice', 'الفواتير'),
        ('Receipt', 'الإيصالات'),
        ('JournalEntry', 'قيود اليومية'),
        ('Account', 'الحسابات'),
        ('Material', 'الأصناف'),
        ('Company', 'الشركات'),
        ('User', 'المستخدمين'),
        ('Report', 'التقارير'),
    ]
    
    PERIOD_CHOICES = [
        ('today', 'اليوم'),
        ('yesterday', 'أمس'),
        ('last_7_days', 'آخر 7 أيام'),
        ('last_30_days', 'آخر 30 يوم'),
        ('this_month', 'هذا الشهر'),
        ('last_month', 'الشهر الماضي'),
        ('custom', 'فترة مخصصة'),
    ]
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث في اسم المستخدم، النموذج، أو معرف الكائن'
        }),
        label='البحث'
    )
    
    action = forms.ChoiceField(
        required=False,
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='الإجراء'
    )
    
    model_name = forms.ChoiceField(
        required=False,
        choices=MODEL_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='النموذج'
    )
    
    performed_by = forms.ModelChoiceField(
        required=False,
        queryset=User.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='المستخدم',
        empty_label='جميع المستخدمين'
    )
    
    period = forms.ChoiceField(
        required=False,
        choices=PERIOD_CHOICES,
        initial='last_7_days',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'onchange': 'toggleCustomDates()'
        }),
        label='الفترة الزمنية'
    )
    
    date_from = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='من تاريخ'
    )
    
    date_to = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'type': 'datetime-local'
        }),
        label='إلى تاريخ'
    )
    
    ip_address = forms.GenericIPAddressField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '192.168.1.1'
        }),
        label='عنوان IP'
    )
    
    def __init__(self, company=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if company:
            # Filter users by company if needed
            from .models import CompanyUser
            user_ids = CompanyUser.objects.filter(
                company=company,
                is_active=True
            ).values_list('user_id', flat=True)
            
            self.fields['performed_by'].queryset = User.objects.filter(
                id__in=user_ids,
                is_active=True
            ).order_by('username')
    
    def get_date_range(self):
        """Get date range based on period selection"""
        period = self.cleaned_data.get('period')
        now = timezone.now()
        
        if period == 'today':
            date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
            date_to = now
        elif period == 'yesterday':
            yesterday = now - timedelta(days=1)
            date_from = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
            date_to = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == 'last_7_days':
            date_from = now - timedelta(days=7)
            date_to = now
        elif period == 'last_30_days':
            date_from = now - timedelta(days=30)
            date_to = now
        elif period == 'this_month':
            date_from = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            date_to = now
        elif period == 'last_month':
            last_month = now.replace(day=1) - timedelta(days=1)
            date_from = last_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            date_to = last_month.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == 'custom':
            date_from = self.cleaned_data.get('date_from')
            date_to = self.cleaned_data.get('date_to')
        else:
            # Default: last 7 days
            date_from = now - timedelta(days=7)
            date_to = now
        
        return date_from, date_to
    
    def clean(self):
        cleaned_data = super().clean()
        period = cleaned_data.get('period')
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        
        if period == 'custom':
            if not date_from or not date_to:
                raise forms.ValidationError('يجب تحديد تاريخ البداية والنهاية للفترة المخصصة')
            
            if date_from > date_to:
                raise forms.ValidationError('تاريخ البداية يجب أن يكون قبل تاريخ النهاية')
        
        return cleaned_data


class UserActivityForm(forms.Form):
    """Form for viewing user activity"""
    
    user = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='المستخدم'
    )
    
    days = forms.IntegerField(
        initial=30,
        min_value=1,
        max_value=365,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '365'
        }),
        label='عدد الأيام'
    )
    
    def __init__(self, company=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if company:
            # Filter users by company
            from .models import CompanyUser
            user_ids = CompanyUser.objects.filter(
                company=company,
                is_active=True
            ).values_list('user_id', flat=True)
            
            self.fields['user'].queryset = User.objects.filter(
                id__in=user_ids,
                is_active=True
            ).order_by('username')


class ObjectHistoryForm(forms.Form):
    """Form for viewing object history"""
    
    model_name = forms.ChoiceField(
        choices=[
            ('Invoice', 'فاتورة'),
            ('Receipt', 'إيصال'),
            ('JournalEntry', 'قيد يومية'),
            ('Account', 'حساب'),
            ('Material', 'صنف'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='نوع النموذج'
    )
    
    object_id = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'معرف الكائن'
        }),
        label='معرف الكائن'
    )


class AuditLogExportForm(forms.Form):
    """Form for exporting audit logs"""
    
    EXPORT_FORMAT_CHOICES = [
        ('excel', 'Excel (.xlsx)'),
        ('csv', 'CSV (.csv)'),
    ]
    
    export_format = forms.ChoiceField(
        choices=EXPORT_FORMAT_CHOICES,
        initial='excel',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='صيغة التصدير'
    )
    
    include_details = forms.BooleanField(
        initial=True,
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين تفاصيل التغييرات'
    )
    
    include_ip_addresses = forms.BooleanField(
        initial=True,
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين عناوين IP'
    )
