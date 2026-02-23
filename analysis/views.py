"""
Business Analysis Views for Daftar (دفتر)
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
import json

from core.models import Company
from .services import (
    FinancialAnalysisService, BusinessKPIService, BusinessInsightsService,
    LLMIntegrationService, AlertService, AnalysisDashboardService
)
from .forms import (
    AnalysisPeriodForm, KPIConfigurationForm, AICoachingRequestForm,
    PredictiveAnalysisForm, BenchmarkingForm, AlertConfigurationForm,
    CustomAnalysisForm
)
from core.audit import AuditLogger, get_client_ip


@login_required
def analysis_dashboard(request):
    """Main analysis dashboard"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Get period from form or use default
    period_form = AnalysisPeriodForm(request.GET or None)
    period_months = 12
    
    if period_form.is_valid():
        period_months = int(period_form.cleaned_data['period_months'])
    
    # Get comprehensive dashboard data
    dashboard_service = AnalysisDashboardService(company)
    dashboard_data = dashboard_service.get_dashboard_data()
    
    # Log dashboard access
    AuditLogger.log_view(
        user=request.user,
        model_name='AnalysisDashboard',
        company=company,
        ip_address=get_client_ip(request)
    )
    
    context = {
        'company': company,
        'dashboard_data': dashboard_data,
        'period_form': period_form,
        'period_months': period_months,
    }
    
    return render(request, 'analysis/dashboard.html', context)


@login_required
def financial_trends(request):
    """Financial trends analysis page"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    period_form = AnalysisPeriodForm(request.GET or None)
    period_months = 12
    
    if period_form.is_valid():
        period_months = int(period_form.cleaned_data['period_months'])
    
    # Get financial analysis data
    financial_service = FinancialAnalysisService(company, period_months)
    
    trends_data = {
        'revenue_trends': financial_service.get_revenue_trends(),
        'expense_trends': financial_service.get_expense_trends(),
        'cash_flow_analysis': financial_service.get_cash_flow_analysis(),
        'profitability_analysis': financial_service.get_profitability_analysis(),
    }
    
    context = {
        'company': company,
        'trends_data': trends_data,
        'period_form': period_form,
        'period_months': period_months,
    }
    
    return render(request, 'analysis/trends.html', context)


@login_required
def ai_coaching(request):
    """AI-powered business coaching page"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    coaching_form = AICoachingRequestForm(request.POST or None)
    coaching_data = None
    
    if request.method == 'POST' and coaching_form.is_valid():
        coaching_area = coaching_form.cleaned_data['coaching_area']
        specific_question = coaching_form.cleaned_data.get('specific_question')
        
        # Get AI coaching recommendations
        llm_service = LLMIntegrationService(company)
        coaching_data = llm_service.generate_ai_coaching(focus_area=coaching_area)
        
        # Log AI coaching request
        AuditLogger.log_action(
            user=request.user,
            action='view',
            model_name='AICoaching',
            object_id=coaching_area,
            changes={
                'coaching_area': coaching_area,
                'question': specific_question or 'عام',
                'timestamp': timezone.now().isoformat()
            },
            company=company,
            ip_address=get_client_ip(request)
        )
        
        messages.success(request, 'تم إنشاء التوجيه المخصص بنجاح')
    
    context = {
        'company': company,
        'coaching_form': coaching_form,
        'coaching_data': coaching_data,
    }
    
    return render(request, 'analysis/ai_coaching.html', context)


@login_required
def business_insights(request):
    """Business insights and recommendations page"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Get business insights
    insights_service = BusinessInsightsService(company)
    insights_data = insights_service.generate_insights()
    
    # Get alerts
    alert_service = AlertService(company)
    alerts_data = alert_service.check_alerts()
    
    context = {
        'company': company,
        'insights_data': insights_data,
        'alerts_data': alerts_data,
    }
    
    return render(request, 'analysis/insights.html', context)


@login_required
def api_analysis_data(request):
    """API endpoint for getting analysis data (for charts and AJAX)"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return JsonResponse({'error': 'No company selected'}, status=400)
    
    company = get_object_or_404(Company, id=current_company_id)
    
    data_type = request.GET.get('type', 'dashboard')
    period_months = int(request.GET.get('period', 12))
    
    try:
        if data_type == 'revenue_trends':
            financial_service = FinancialAnalysisService(company, period_months)
            data = financial_service.get_revenue_trends()
        elif data_type == 'expense_trends':
            financial_service = FinancialAnalysisService(company, period_months)
            data = financial_service.get_expense_trends()
        elif data_type == 'cash_flow':
            financial_service = FinancialAnalysisService(company, period_months)
            data = financial_service.get_cash_flow_analysis()
        elif data_type == 'kpis':
            kpi_service = BusinessKPIService(company)
            data = {
                'sales': kpi_service.get_sales_kpis(),
                'cash': kpi_service.get_cash_kpis(),
                'activity': kpi_service.get_activity_kpis()
            }
        elif data_type == 'alerts':
            alert_service = AlertService(company)
            data = alert_service.check_alerts()
        else:
            return JsonResponse({'error': 'Invalid data type'}, status=400)
        
        return JsonResponse({
            'success': True,
            'data': data,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)