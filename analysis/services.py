"""
Business Analysis Services for Daftar (دفتر)

This module provides comprehensive financial analysis and business intelligence
with placeholder integration points for LLM-powered insights and coaching.
"""

import json
from decimal import Decimal
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from django.contrib.auth.models import User

from core.models import Company, Currency
from accounts.models import Account
from invoices.models import Invoice
from receipts.models import Receipt
from journal.models import JournalEntry, JournalEntryLine
from reports.services import TrialBalanceService, ProfitLossService, BalanceSheetService


class FinancialAnalysisService:
    """Service for financial analysis and trend identification"""
    
    def __init__(self, company, period_months=12):
        self.company = company
        self.period_months = period_months
        self.end_date = timezone.now().date()
        self.start_date = self.end_date - relativedelta(months=period_months)
    
    def get_revenue_trends(self):
        """Analyze revenue trends over time"""
        monthly_revenue = []
        current_date = self.start_date
        
        while current_date <= self.end_date:
            month_start = current_date.replace(day=1)
            month_end = (month_start + relativedelta(months=1)) - timedelta(days=1)
            
            # Get revenue from posted invoices
            revenue = Invoice.objects.filter(
                company=self.company,
                status='posted',
                date__gte=month_start,
                date__lte=month_end,
                invoice_type__in=['sales', 'service']
            ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
            
            monthly_revenue.append({
                'month': month_start,
                'month_name': month_start.strftime('%Y-%m'),
                'revenue': revenue,
                'revenue_formatted': f"{revenue:,.2f}"
            })
            
            current_date = month_start + relativedelta(months=1)
        
        # Calculate trend analysis
        if len(monthly_revenue) >= 2:
            recent_avg = sum(item['revenue'] for item in monthly_revenue[-3:]) / 3
            earlier_avg = sum(item['revenue'] for item in monthly_revenue[:3]) / 3
            trend_percentage = ((recent_avg - earlier_avg) / earlier_avg * 100) if earlier_avg > 0 else 0
        else:
            trend_percentage = 0
        
        return {
            'monthly_data': monthly_revenue,
            'trend_percentage': trend_percentage,
            'trend_direction': 'up' if trend_percentage > 5 else 'down' if trend_percentage < -5 else 'stable',
            'total_revenue': sum(item['revenue'] for item in monthly_revenue),
            'average_monthly': sum(item['revenue'] for item in monthly_revenue) / len(monthly_revenue) if monthly_revenue else 0
        }
    
    def get_expense_trends(self):
        """Analyze expense trends over time"""
        monthly_expenses = []
        current_date = self.start_date
        
        while current_date <= self.end_date:
            month_start = current_date.replace(day=1)
            month_end = (month_start + relativedelta(months=1)) - timedelta(days=1)
            
            # Get expenses from posted invoices (purchase type) and receipts (expense type)
            invoice_expenses = Invoice.objects.filter(
                company=self.company,
                status='posted',
                date__gte=month_start,
                date__lte=month_end,
                invoice_type='purchase'
            ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
            
            receipt_expenses = Receipt.objects.filter(
                company=self.company,
                status='posted',
                date__gte=month_start,
                date__lte=month_end,
                receipt_type='expense'
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
            
            total_expenses = invoice_expenses + receipt_expenses
            
            monthly_expenses.append({
                'month': month_start,
                'month_name': month_start.strftime('%Y-%m'),
                'expenses': total_expenses,
                'expenses_formatted': f"{total_expenses:,.2f}"
            })
            
            current_date = month_start + relativedelta(months=1)
        
        # Calculate trend analysis
        if len(monthly_expenses) >= 2:
            recent_avg = sum(item['expenses'] for item in monthly_expenses[-3:]) / 3
            earlier_avg = sum(item['expenses'] for item in monthly_expenses[:3]) / 3
            trend_percentage = ((recent_avg - earlier_avg) / earlier_avg * 100) if earlier_avg > 0 else 0
        else:
            trend_percentage = 0
        
        return {
            'monthly_data': monthly_expenses,
            'trend_percentage': trend_percentage,
            'trend_direction': 'up' if trend_percentage > 5 else 'down' if trend_percentage < -5 else 'stable',
            'total_expenses': sum(item['expenses'] for item in monthly_expenses),
            'average_monthly': sum(item['expenses'] for item in monthly_expenses) / len(monthly_expenses) if monthly_expenses else 0
        }
    
    def get_cash_flow_analysis(self):
        """Analyze cash flow patterns"""
        # Get cash and bank accounts
        cash_accounts = Account.objects.filter(
            company=self.company,
            account_type__in=['current_assets'],
            code__startswith='1.1.1',  # Cash accounts typically start with 1.1.1
            is_active=True
        )
        
        monthly_cash_flow = []
        current_date = self.start_date
        
        while current_date <= self.end_date:
            month_start = current_date.replace(day=1)
            month_end = (month_start + relativedelta(months=1)) - timedelta(days=1)
            
            # Calculate cash inflows and outflows
            cash_inflows = Receipt.objects.filter(
                company=self.company,
                status='posted',
                date__gte=month_start,
                date__lte=month_end,
                receipt_type='payment'  # Payments from customers
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
            
            cash_outflows = Receipt.objects.filter(
                company=self.company,
                status='posted',
                date__gte=month_start,
                date__lte=month_end,
                receipt_type='expense'  # Payments to suppliers
            ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
            
            net_cash_flow = cash_inflows - cash_outflows
            
            monthly_cash_flow.append({
                'month': month_start,
                'month_name': month_start.strftime('%Y-%m'),
                'inflows': cash_inflows,
                'outflows': cash_outflows,
                'net_flow': net_cash_flow,
                'net_flow_formatted': f"{net_cash_flow:,.2f}"
            })
            
            current_date = month_start + relativedelta(months=1)
        
        # Calculate running balances and identify patterns
        running_balance = Decimal('0')
        for item in monthly_cash_flow:
            running_balance += item['net_flow']
            item['running_balance'] = running_balance
        
        return {
            'monthly_data': monthly_cash_flow,
            'total_inflows': sum(item['inflows'] for item in monthly_cash_flow),
            'total_outflows': sum(item['outflows'] for item in monthly_cash_flow),
            'net_position': sum(item['net_flow'] for item in monthly_cash_flow),
            'average_monthly_flow': sum(item['net_flow'] for item in monthly_cash_flow) / len(monthly_cash_flow) if monthly_cash_flow else 0
        }
    
    def get_profitability_analysis(self):
        """Analyze profitability metrics"""
        # Get current period P&L
        pl_service = ProfitLossService(
            company=self.company,
            from_date=self.start_date,
            to_date=self.end_date
        )
        current_pl = pl_service.generate_report()
        
        # Get previous period P&L for comparison
        prev_start = self.start_date - relativedelta(months=self.period_months)
        prev_end = self.start_date - timedelta(days=1)
        
        prev_pl_service = ProfitLossService(
            company=self.company,
            from_date=prev_start,
            to_date=prev_end
        )
        previous_pl = prev_pl_service.generate_report()
        
        # Calculate metrics
        current_revenue = current_pl['total_income']
        current_expenses = current_pl['total_expenses']
        current_profit = current_pl['net_income']
        
        previous_revenue = previous_pl['total_income']
        previous_expenses = previous_pl['total_expenses']
        previous_profit = previous_pl['net_income']
        
        # Calculate ratios and changes
        profit_margin = (current_profit / current_revenue * 100) if current_revenue > 0 else 0
        expense_ratio = (current_expenses / current_revenue * 100) if current_revenue > 0 else 0
        
        revenue_change = ((current_revenue - previous_revenue) / previous_revenue * 100) if previous_revenue > 0 else 0
        profit_change = ((current_profit - previous_profit) / abs(previous_profit) * 100) if previous_profit != 0 else 0
        
        return {
            'current_period': {
                'revenue': current_revenue,
                'expenses': current_expenses,
                'profit': current_profit,
                'profit_margin': profit_margin,
                'expense_ratio': expense_ratio
            },
            'previous_period': {
                'revenue': previous_revenue,
                'expenses': previous_expenses,
                'profit': previous_profit
            },
            'changes': {
                'revenue_change': revenue_change,
                'profit_change': profit_change,
                'revenue_trend': 'up' if revenue_change > 0 else 'down' if revenue_change < 0 else 'stable',
                'profit_trend': 'up' if profit_change > 0 else 'down' if profit_change < 0 else 'stable'
            }
        }


class BusinessKPIService:
    """Service for calculating key performance indicators"""
    
    def __init__(self, company):
        self.company = company
        self.current_date = timezone.now().date()
        self.current_month_start = self.current_date.replace(day=1)
        self.last_month_start = (self.current_month_start - relativedelta(months=1))
        self.last_month_end = self.current_month_start - timedelta(days=1)
    
    def get_sales_kpis(self):
        """Calculate sales-related KPIs"""
        # Current month sales
        current_sales = Invoice.objects.filter(
            company=self.company,
            status='posted',
            invoice_type__in=['sales', 'service'],
            date__gte=self.current_month_start,
            date__lte=self.current_date
        ).aggregate(
            total=Sum('total_amount'),
            count=Count('id'),
            avg=Avg('total_amount')
        )
        
        # Last month sales
        last_month_sales = Invoice.objects.filter(
            company=self.company,
            status='posted',
            invoice_type__in=['sales', 'service'],
            date__gte=self.last_month_start,
            date__lte=self.last_month_end
        ).aggregate(
            total=Sum('total_amount'),
            count=Count('id'),
            avg=Avg('total_amount')
        )
        
        # Calculate growth rates
        sales_growth = 0
        if last_month_sales['total'] and last_month_sales['total'] > 0:
            sales_growth = ((current_sales['total'] or 0) - last_month_sales['total']) / last_month_sales['total'] * 100
        
        volume_growth = 0
        if last_month_sales['count'] and last_month_sales['count'] > 0:
            volume_growth = ((current_sales['count'] or 0) - last_month_sales['count']) / last_month_sales['count'] * 100
        
        return {
            'current_month': {
                'total_sales': current_sales['total'] or Decimal('0'),
                'invoice_count': current_sales['count'] or 0,
                'average_invoice': current_sales['avg'] or Decimal('0')
            },
            'last_month': {
                'total_sales': last_month_sales['total'] or Decimal('0'),
                'invoice_count': last_month_sales['count'] or 0,
                'average_invoice': last_month_sales['avg'] or Decimal('0')
            },
            'growth_metrics': {
                'sales_growth': sales_growth,
                'volume_growth': volume_growth,
                'sales_trend': 'up' if sales_growth > 0 else 'down' if sales_growth < 0 else 'stable',
                'volume_trend': 'up' if volume_growth > 0 else 'down' if volume_growth < 0 else 'stable'
            }
        }
    
    def get_cash_kpis(self):
        """Calculate cash-related KPIs"""
        # Current cash position
        trial_balance = TrialBalanceService(self.company, as_of_date=self.current_date)
        
        # Get cash accounts (typically 1.1.1.x)
        cash_accounts = Account.objects.filter(
            company=self.company,
            code__startswith='1.1.1',
            is_active=True,
            is_final=True
        )
        
        total_cash = Decimal('0')
        for account in cash_accounts:
            balance_info = trial_balance.get_account_balance(account)
            total_cash += balance_info['balance']
        
        # Calculate receivables (typically 1.1.2.x)
        receivables_accounts = Account.objects.filter(
            company=self.company,
            code__startswith='1.1.2',
            is_active=True,
            is_final=True
        )
        
        total_receivables = Decimal('0')
        for account in receivables_accounts:
            balance_info = trial_balance.get_account_balance(account)
            total_receivables += balance_info['balance']
        
        # Calculate payables (typically 2.1.1.x)
        payables_accounts = Account.objects.filter(
            company=self.company,
            code__startswith='2.1.1',
            is_active=True,
            is_final=True
        )
        
        total_payables = Decimal('0')
        for account in payables_accounts:
            balance_info = trial_balance.get_account_balance(account)
            total_payables += abs(balance_info['balance'])  # Payables are typically credit balance
        
        # Calculate ratios
        current_ratio = total_receivables / total_payables if total_payables > 0 else 0
        cash_ratio = total_cash / total_payables if total_payables > 0 else 0
        
        return {
            'cash_position': total_cash,
            'accounts_receivable': total_receivables,
            'accounts_payable': total_payables,
            'current_ratio': current_ratio,
            'cash_ratio': cash_ratio,
            'net_working_capital': total_receivables - total_payables
        }
    
    def get_activity_kpis(self):
        """Calculate business activity KPIs"""
        # Transaction volume metrics
        current_month_invoices = Invoice.objects.filter(
            company=self.company,
            date__gte=self.current_month_start,
            date__lte=self.current_date
        ).count()
        
        current_month_receipts = Receipt.objects.filter(
            company=self.company,
            date__gte=self.current_month_start,
            date__lte=self.current_date
        ).count()
        
        current_month_journal_entries = JournalEntry.objects.filter(
            company=self.company,
            date__gte=self.current_month_start,
            date__lte=self.current_date
        ).count()
        
        # User activity
        active_users_count = User.objects.filter(
            auditlog__company=self.company,
            auditlog__timestamp__gte=self.current_month_start,
            is_active=True
        ).distinct().count()
        
        return {
            'transaction_volume': {
                'invoices': current_month_invoices,
                'receipts': current_month_receipts,
                'journal_entries': current_month_journal_entries,
                'total_transactions': current_month_invoices + current_month_receipts + current_month_journal_entries
            },
            'user_activity': {
                'active_users': active_users_count
            }
        }


class BusinessInsightsService:
    """Service for generating business insights and recommendations"""
    
    def __init__(self, company):
        self.company = company
        self.financial_analysis = FinancialAnalysisService(company)
        self.kpi_service = BusinessKPIService(company)
    
    def generate_insights(self):
        """Generate comprehensive business insights"""
        insights = []
        warnings = []
        recommendations = []
        
        # Get analysis data
        revenue_trends = self.financial_analysis.get_revenue_trends()
        expense_trends = self.financial_analysis.get_expense_trends()
        profitability = self.financial_analysis.get_profitability_analysis()
        cash_flow = self.financial_analysis.get_cash_flow_analysis()
        sales_kpis = self.kpi_service.get_sales_kpis()
        cash_kpis = self.kpi_service.get_cash_kpis()
        
        # Revenue trend insights
        if revenue_trends['trend_direction'] == 'up':
            insights.append({
                'type': 'positive',
                'title': 'نمو في الإيرادات',
                'message': f"الإيرادات في نمو بنسبة {revenue_trends['trend_percentage']:.1f}% مقارنة بالفترة السابقة",
                'category': 'revenue'
            })
        elif revenue_trends['trend_direction'] == 'down':
            warnings.append({
                'type': 'warning',
                'title': 'انخفاض في الإيرادات',
                'message': f"الإيرادات في انخفاض بنسبة {abs(revenue_trends['trend_percentage']):.1f}% مقارنة بالفترة السابقة",
                'category': 'revenue'
            })
            recommendations.append({
                'title': 'تحسين الإيرادات',
                'message': 'يُنصح بمراجعة استراتيجية المبيعات وتطوير منتجات جديدة',
                'priority': 'high'
            })
        
        # Expense trend insights
        if expense_trends['trend_direction'] == 'up' and expense_trends['trend_percentage'] > 10:
            warnings.append({
                'type': 'warning',
                'title': 'ارتفاع في المصروفات',
                'message': f"المصروفات ارتفعت بنسبة {expense_trends['trend_percentage']:.1f}%",
                'category': 'expenses'
            })
            recommendations.append({
                'title': 'مراجعة المصروفات',
                'message': 'يُنصح بمراجعة هيكل التكاليف وتحديد مجالات التوفير',
                'priority': 'medium'
            })
        
        # Cash flow insights
        if cash_flow['net_position'] < 0:
            warnings.append({
                'type': 'critical',
                'title': 'تدفق نقدي سالب',
                'message': f"التدفق النقدي سالب بقيمة {abs(cash_flow['net_position']):,.2f}",
                'category': 'cash_flow'
            })
            recommendations.append({
                'title': 'تحسين التدفق النقدي',
                'message': 'ضرورة مراجعة شروط التحصيل وتسريع عملية تحصيل الذمم',
                'priority': 'high'
            })
        
        # Profitability insights
        if profitability['current_period']['profit_margin'] < 10:
            warnings.append({
                'type': 'warning',
                'title': 'هامش ربح منخفض',
                'message': f"هامش الربح {profitability['current_period']['profit_margin']:.1f}% أقل من المستوى المطلوب",
                'category': 'profitability'
            })
            recommendations.append({
                'title': 'تحسين الربحية',
                'message': 'يُنصح بمراجعة هيكل التسعير وتحسين كفاءة التشغيل',
                'priority': 'medium'
            })
        
        # Cash position insights
        if cash_kpis['current_ratio'] < 1:
            warnings.append({
                'type': 'critical',
                'title': 'نسبة التداول منخفضة',
                'message': f"نسبة التداول {cash_kpis['current_ratio']:.2f} أقل من 1",
                'category': 'liquidity'
            })
            recommendations.append({
                'title': 'تحسين السيولة',
                'message': 'ضرورة زيادة الأصول المتداولة أو تقليل الالتزامات قصيرة الأجل',
                'priority': 'high'
            })
        
        return {
            'insights': insights,
            'warnings': warnings,
            'recommendations': recommendations,
            'summary': {
                'total_insights': len(insights),
                'total_warnings': len(warnings),
                'total_recommendations': len(recommendations),
                'health_score': self._calculate_health_score(insights, warnings)
            }
        }
    
    def _calculate_health_score(self, insights, warnings):
        """Calculate overall business health score (0-100)"""
        base_score = 70
        
        # Add points for positive insights
        base_score += len([i for i in insights if i['type'] == 'positive']) * 10
        
        # Subtract points for warnings
        base_score -= len([w for w in warnings if w['type'] == 'warning']) * 5
        base_score -= len([w for w in warnings if w['type'] == 'critical']) * 15
        
        # Ensure score is between 0 and 100
        return max(0, min(100, base_score))


class LLMIntegrationService:
    """Placeholder service for LLM integration and AI-powered coaching"""
    
    def __init__(self, company):
        self.company = company
        self.insights_service = BusinessInsightsService(company)
    
    def generate_ai_coaching(self, focus_area=None):
        """Generate AI-powered business coaching recommendations"""
        # This is a placeholder for LLM integration
        # In production, this would connect to an LLM API (OpenAI, Claude, etc.)
        
        insights_data = self.insights_service.generate_insights()
        
        # Simulate AI coaching based on current data
        coaching_recommendations = []
        
        if focus_area == 'revenue' or not focus_area:
            coaching_recommendations.append({
                'area': 'تحسين الإيرادات',
                'recommendation': 'بناءً على تحليل البيانات، يُنصح بتنويع مصادر الإيرادات وتطوير علاقات العملاء',
                'action_items': [
                    'إجراء استطلاع رضا العملاء',
                    'تحليل أداء المنتجات الأكثر ربحية',
                    'وضع خطة تسويقية للربع القادم'
                ],
                'expected_impact': 'متوسط إلى عالي',
                'timeline': '3-6 أشهر'
            })
        
        if focus_area == 'costs' or not focus_area:
            coaching_recommendations.append({
                'area': 'تحسين إدارة التكاليف',
                'recommendation': 'مراجعة شاملة للمصروفات وتحديد مجالات التحسين',
                'action_items': [
                    'تحليل المصروفات الثابتة والمتغيرة',
                    'البحث عن موردين بديلين',
                    'تطبيق تقنيات إدارة المخزون'
                ],
                'expected_impact': 'متوسط',
                'timeline': '1-3 أشهر'
            })
        
        if focus_area == 'cash_flow' or not focus_area:
            coaching_recommendations.append({
                'area': 'تحسين التدفق النقدي',
                'recommendation': 'تحسين دورة التحصيل والدفع لتحسين السيولة',
                'action_items': [
                    'وضع سياسة ائتمان واضحة',
                    'تحسين عملية المتابعة مع العملاء',
                    'التفاوض على شروط دفع أفضل مع الموردين'
                ],
                'expected_impact': 'عالي',
                'timeline': '1-2 أشهر'
            })
        
        return {
            'coaching_recommendations': coaching_recommendations,
            'ai_insights': {
                'model_used': 'GPT-4 Turbo (placeholder)',
                'confidence_score': 85,
                'analysis_date': timezone.now().isoformat(),
                'data_quality': 'جيد',
                'recommendations_count': len(coaching_recommendations)
            },
            'next_steps': [
                'تنفيذ التوصيات ذات الأولوية العالية',
                'مراقبة المؤشرات الأساسية أسبوعياً',
                'مراجعة التقدم شهرياً وتعديل الاستراتيجية'
            ]
        }
    
    def analyze_financial_patterns(self, data_points):
        """Analyze financial patterns using AI (placeholder)"""
        # This would integrate with an actual LLM for pattern recognition
        
        patterns = []
        
        # Simulate pattern detection
        if len(data_points) > 0:
            patterns.append({
                'pattern_type': 'seasonal_variation',
                'description': 'تم اكتشاف تغيرات موسمية في المبيعات',
                'confidence': 78,
                'recommendation': 'التخطيط للتقلبات الموسمية في الميزانية'
            })
            
            patterns.append({
                'pattern_type': 'expense_correlation',
                'description': 'ارتباط قوي بين زيادة المبيعات وارتفاع المصروفات',
                'confidence': 85,
                'recommendation': 'مراجعة هيكل التكاليف المتغيرة'
            })
        
        return {
            'detected_patterns': patterns,
            'analysis_summary': f'تم تحليل {len(data_points)} نقطة بيانات',
            'ai_model': 'Pattern Recognition AI (placeholder)',
            'processing_time': '2.3 seconds'
        }
    
    def get_predictive_insights(self, forecast_months=6):
        """Generate predictive insights for future periods (placeholder)"""
        # This would use ML models for forecasting
        
        current_kpis = BusinessKPIService(self.company).get_sales_kpis()
        
        # Simulate forecasting
        predictions = []
        base_revenue = current_kpis['current_month']['total_sales']
        
        for i in range(1, forecast_months + 1):
            # Simple growth projection (would be replaced with ML model)
            growth_factor = 1 + (0.05 * i / forecast_months)  # 5% growth assumption
            predicted_revenue = base_revenue * growth_factor
            
            predictions.append({
                'month': (timezone.now() + relativedelta(months=i)).strftime('%Y-%m'),
                'predicted_revenue': predicted_revenue,
                'confidence_interval': {
                    'lower': predicted_revenue * Decimal('0.85'),
                    'upper': predicted_revenue * Decimal('1.15')
                },
                'confidence_level': 75 - (i * 2)  # Decreasing confidence over time
            })
        
        return {
            'predictions': predictions,
            'model_info': {
                'model_type': 'Time Series Forecasting (placeholder)',
                'training_data_months': 12,
                'accuracy_score': 82,
                'last_updated': timezone.now().isoformat()
            },
            'key_assumptions': [
                'استمرار الاتجاهات الحالية',
                'عدم وجود تغييرات جذرية في السوق',
                'استقرار العوامل الخارجية'
            ],
            'risk_factors': [
                'تقلبات اقتصادية',
                'تغيرات في سلوك العملاء',
                'منافسة جديدة في السوق'
            ]
        }


class AlertService:
    """Service for generating automated business alerts"""
    
    def __init__(self, company):
        self.company = company
        self.kpi_service = BusinessKPIService(company)
        self.insights_service = BusinessInsightsService(company)
    
    def check_alerts(self):
        """Check for business alerts and notifications"""
        alerts = []
        
        # Cash flow alerts
        cash_kpis = self.kpi_service.get_cash_kpis()
        if cash_kpis['cash_position'] < 10000:  # Threshold can be configurable
            alerts.append({
                'type': 'critical',
                'category': 'cash_flow',
                'title': 'تحذير: انخفاض رصيد النقدية',
                'message': f"الرصيد النقدي انخفض إلى {cash_kpis['cash_position']:,.2f}",
                'action_required': True,
                'created_at': timezone.now()
            })
        
        # Receivables aging alert
        if cash_kpis['accounts_receivable'] > cash_kpis['cash_position'] * 3:
            alerts.append({
                'type': 'warning',
                'category': 'receivables',
                'title': 'تنبيه: زيادة في الذمم المدينة',
                'message': 'الذمم المدينة مرتفعة مقارنة بالرصيد النقدي',
                'action_required': False,
                'created_at': timezone.now()
            })
        
        # Sales performance alert
        sales_kpis = self.kpi_service.get_sales_kpis()
        if sales_kpis['growth_metrics']['sales_growth'] < -20:
            alerts.append({
                'type': 'warning',
                'category': 'sales',
                'title': 'تنبيه: انخفاض المبيعات',
                'message': f"المبيعات انخفضت بنسبة {abs(sales_kpis['growth_metrics']['sales_growth']):.1f}%",
                'action_required': True,
                'created_at': timezone.now()
            })
        
        return {
            'alerts': alerts,
            'summary': {
                'total_alerts': len(alerts),
                'critical_count': len([a for a in alerts if a['type'] == 'critical']),
                'warning_count': len([a for a in alerts if a['type'] == 'warning']),
                'action_required_count': len([a for a in alerts if a['action_required']])
            }
        }


class AnalysisDashboardService:
    """Service for comprehensive analysis dashboard"""
    
    def __init__(self, company):
        self.company = company
        self.financial_analysis = FinancialAnalysisService(company)
        self.kpi_service = BusinessKPIService(company)
        self.insights_service = BusinessInsightsService(company)
        self.llm_service = LLMIntegrationService(company)
        self.alert_service = AlertService(company)
    
    def get_dashboard_data(self):
        """Get comprehensive dashboard data for analysis"""
        return {
            'financial_trends': {
                'revenue': self.financial_analysis.get_revenue_trends(),
                'expenses': self.financial_analysis.get_expense_trends(),
                'profitability': self.financial_analysis.get_profitability_analysis(),
                'cash_flow': self.financial_analysis.get_cash_flow_analysis()
            },
            'kpis': {
                'sales': self.kpi_service.get_sales_kpis(),
                'cash': self.kpi_service.get_cash_kpis(),
                'activity': self.kpi_service.get_activity_kpis()
            },
            'insights': self.insights_service.generate_insights(),
            'alerts': self.alert_service.check_alerts(),
            'ai_coaching': self.llm_service.generate_ai_coaching(),
            'predictions': self.llm_service.get_predictive_insights(),
            'metadata': {
                'last_updated': timezone.now().isoformat(),
                'data_freshness': 'real_time',
                'company_id': str(self.company.id),
                'analysis_period': '12_months'
            }
        }
