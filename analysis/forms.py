"""
Forms for Business Analysis in Daftar (دفتر)
"""

from django import forms
from django.utils import timezone
from datetime import timedelta
from dateutil.relativedelta import relativedelta


class AnalysisPeriodForm(forms.Form):
    """Form for selecting analysis period"""
    
    PERIOD_CHOICES = [
        (3, '3 أشهر'),
        (6, '6 أشهر'),
        (12, '12 شهر (افتراضي)'),
        (18, '18 شهر'),
        (24, '24 شهر'),
        (36, '3 سنوات'),
    ]
    
    period_months = forms.ChoiceField(
        choices=PERIOD_CHOICES,
        initial=12,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='فترة التحليل'
    )
    
    include_predictions = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين التوقعات المستقبلية'
    )
    
    focus_area = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'تحليل شامل'),
            ('revenue', 'الإيرادات'),
            ('costs', 'التكاليف'),
            ('cash_flow', 'التدفق النقدي'),
            ('profitability', 'الربحية'),
            ('efficiency', 'الكفاءة التشغيلية'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='التركيز على'
    )


class KPIConfigurationForm(forms.Form):
    """Form for configuring KPI thresholds and settings"""
    
    # Cash flow thresholds
    min_cash_balance = forms.DecimalField(
        initial=10000,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '1000'
        }),
        label='الحد الأدنى للرصيد النقدي'
    )
    
    # Profitability thresholds
    min_profit_margin = forms.DecimalField(
        initial=10.0,
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5'
        }),
        label='الحد الأدنى لهامش الربح (%)'
    )
    
    # Liquidity thresholds
    min_current_ratio = forms.DecimalField(
        initial=1.0,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.1'
        }),
        label='الحد الأدنى لنسبة التداول'
    )
    
    # Sales growth thresholds
    min_sales_growth = forms.DecimalField(
        initial=0.0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '1.0'
        }),
        label='الحد الأدنى لنمو المبيعات (%)'
    )
    
    # Alert settings
    enable_email_alerts = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تفعيل التنبيهات بالبريد الإلكتروني'
    )
    
    enable_dashboard_alerts = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تفعيل التنبيهات على لوحة التحكم'
    )


class AICoachingRequestForm(forms.Form):
    """Form for requesting AI coaching and insights"""
    
    COACHING_AREAS = [
        ('revenue', 'تحسين الإيرادات'),
        ('costs', 'إدارة التكاليف'),
        ('cash_flow', 'إدارة التدفق النقدي'),
        ('profitability', 'زيادة الربحية'),
        ('efficiency', 'تحسين الكفاءة'),
        ('growth', 'استراتيجيات النمو'),
        ('risk_management', 'إدارة المخاطر'),
        ('market_analysis', 'تحليل السوق'),
    ]
    
    coaching_area = forms.ChoiceField(
        choices=COACHING_AREAS,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='مجال التوجيه المطلوب'
    )
    
    specific_question = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'اكتب سؤالاً محدداً أو اتركه فارغاً للحصول على توجيه عام'
        }),
        label='سؤال محدد (اختياري)'
    )
    
    urgency = forms.ChoiceField(
        choices=[
            ('low', 'منخفضة'),
            ('medium', 'متوسطة'),
            ('high', 'عالية'),
            ('urgent', 'عاجلة'),
        ],
        initial='medium',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='الأولوية'
    )
    
    include_action_plan = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين خطة عمل تفصيلية'
    )


class PredictiveAnalysisForm(forms.Form):
    """Form for configuring predictive analysis"""
    
    forecast_months = forms.IntegerField(
        initial=6,
        min_value=1,
        max_value=24,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '24'
        }),
        label='فترة التوقع (أشهر)'
    )
    
    prediction_type = forms.MultipleChoiceField(
        choices=[
            ('revenue', 'الإيرادات'),
            ('expenses', 'المصروفات'),
            ('cash_flow', 'التدفق النقدي'),
            ('profit', 'الربح'),
            ('sales_volume', 'حجم المبيعات'),
        ],
        initial=['revenue', 'cash_flow'],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        label='نوع التوقعات'
    )
    
    confidence_level = forms.ChoiceField(
        choices=[
            (80, '80% (سريع)'),
            (85, '85% (متوسط)'),
            (90, '90% (دقيق)'),
            (95, '95% (عالي الدقة)'),
        ],
        initial=85,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='مستوى الثقة'
    )
    
    include_scenarios = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين سيناريوهات متعددة (متفائل، واقعي، متشائم)'
    )


class BenchmarkingForm(forms.Form):
    """Form for industry benchmarking (placeholder)"""
    
    INDUSTRY_CHOICES = [
        ('retail', 'البيع بالتجزئة'),
        ('services', 'الخدمات'),
        ('manufacturing', 'التصنيع'),
        ('construction', 'البناء والإنشاءات'),
        ('technology', 'التكنولوجيا'),
        ('healthcare', 'الرعاية الصحية'),
        ('education', 'التعليم'),
        ('other', 'أخرى'),
    ]
    
    industry = forms.ChoiceField(
        choices=INDUSTRY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='القطاع'
    )
    
    company_size = forms.ChoiceField(
        choices=[
            ('micro', 'صغيرة جداً (1-4 موظفين)'),
            ('small', 'صغيرة (5-49 موظف)'),
            ('medium', 'متوسطة (50-249 موظف)'),
            ('large', 'كبيرة (250+ موظف)'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='حجم الشركة'
    )
    
    geographic_region = forms.ChoiceField(
        choices=[
            ('local', 'محلي'),
            ('national', 'وطني'),
            ('regional', 'إقليمي'),
            ('international', 'دولي'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='النطاق الجغرافي'
    )
    
    compare_metrics = forms.MultipleChoiceField(
        choices=[
            ('profit_margin', 'هامش الربح'),
            ('revenue_growth', 'نمو الإيرادات'),
            ('expense_ratio', 'نسبة المصروفات'),
            ('current_ratio', 'نسبة التداول'),
            ('asset_turnover', 'دوران الأصول'),
        ],
        initial=['profit_margin', 'revenue_growth'],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        label='المؤشرات للمقارنة'
    )


class AlertConfigurationForm(forms.Form):
    """Form for configuring business alerts"""
    
    # Revenue alerts
    revenue_decline_threshold = forms.DecimalField(
        initial=10.0,
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '1.0'
        }),
        label='تنبيه عند انخفاض الإيرادات بنسبة (%)'
    )
    
    # Cash alerts
    low_cash_threshold = forms.DecimalField(
        initial=10000,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '1000'
        }),
        label='تنبيه عند انخفاض النقدية إلى'
    )
    
    # Receivables alerts
    overdue_receivables_days = forms.IntegerField(
        initial=60,
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1'
        }),
        label='تنبيه الذمم المتأخرة (أيام)'
    )
    
    # Expense alerts
    expense_increase_threshold = forms.DecimalField(
        initial=15.0,
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '1.0'
        }),
        label='تنبيه عند زيادة المصروفات بنسبة (%)'
    )
    
    # Alert frequency
    alert_frequency = forms.ChoiceField(
        choices=[
            ('daily', 'يومي'),
            ('weekly', 'أسبوعي'),
            ('monthly', 'شهري'),
        ],
        initial='weekly',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='تكرار التنبيهات'
    )
    
    # Notification methods
    email_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='إشعارات البريد الإلكتروني'
    )
    
    dashboard_notifications = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='إشعارات لوحة التحكم'
    )


class CustomAnalysisForm(forms.Form):
    """Form for creating custom analysis reports"""
    
    analysis_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'مثال: تحليل الربعية الأولى'
        }),
        label='اسم التحليل'
    )
    
    analysis_type = forms.ChoiceField(
        choices=[
            ('trend', 'تحليل الاتجاهات'),
            ('comparison', 'تحليل مقارن'),
            ('performance', 'تحليل الأداء'),
            ('efficiency', 'تحليل الكفاءة'),
            ('risk', 'تحليل المخاطر'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='نوع التحليل'
    )
    
    date_range_start = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='من تاريخ'
    )
    
    date_range_end = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='إلى تاريخ'
    )
    
    metrics_to_include = forms.MultipleChoiceField(
        choices=[
            ('revenue', 'الإيرادات'),
            ('expenses', 'المصروفات'),
            ('profit', 'الربح'),
            ('cash_flow', 'التدفق النقدي'),
            ('receivables', 'الذمم المدينة'),
            ('payables', 'الذمم الدائنة'),
            ('inventory', 'المخزون'),
            ('assets', 'الأصول'),
        ],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        label='المؤشرات المراد تحليلها'
    )
    
    include_charts = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين الرسوم البيانية'
    )
    
    include_recommendations = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='تضمين التوصيات'
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('date_range_start')
        end_date = cleaned_data.get('date_range_end')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError('تاريخ البداية يجب أن يكون قبل تاريخ النهاية')
        
        return cleaned_data
