"""
Financial Reports Views for Daftar (دفتر)
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import json

from core.models import Company
from .services import (
    TrialBalanceService, ProfitLossService, 
    BalanceSheetService, CashFlowService
)
from .forms import (
    TrialBalanceForm, ProfitLossForm, 
    BalanceSheetForm, CashFlowForm, 
    AccountStatementForm, ReportExportForm
)
from .utils import export_to_excel, export_to_pdf, export_to_csv


@login_required
def reports_index(request):
    """Reports dashboard/index page"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    context = {
        'company': company,
    }
    
    return render(request, 'reports/index.html', context)


@login_required
def trial_balance(request):
    """Trial Balance report"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = TrialBalanceForm(company, request.GET or None)
    
    report_data = None
    if form.is_valid():
        as_of_date = form.cleaned_data['as_of_date']
        include_zero = form.cleaned_data['include_zero_balances']
        account_type = form.cleaned_data.get('account_type')
        
        service = TrialBalanceService(company, as_of_date=as_of_date)
        report_data = service.generate_report()
        
        # Filter by account type if specified
        if account_type and report_data:
            report_data['accounts'] = [
                acc for acc in report_data['accounts'] 
                if acc['account'].account_type == account_type
            ]
        
        # Filter zero balances if not requested
        if not include_zero and report_data:
            report_data['accounts'] = [
                acc for acc in report_data['accounts']
                if acc['debit'] != 0 or acc['credit'] != 0
            ]
    
    context = {
        'company': company,
        'form': form,
        'report_data': report_data,
        'report_type': 'trial_balance'
    }
    
    return render(request, 'reports/trial_balance.html', context)


@login_required
def profit_loss(request):
    """Profit & Loss Statement"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = ProfitLossForm(company, request.GET or None)
    
    report_data = None
    if form.is_valid():
        period_type = form.cleaned_data['period_type']
        from_date = form.cleaned_data.get('from_date')
        to_date = form.cleaned_data.get('to_date')
        
        # Handle predefined periods
        if period_type != 'custom':
            from_date, to_date = get_predefined_period(period_type)
        
        service = ProfitLossService(company, from_date=from_date, to_date=to_date)
        report_data = service.generate_report()
        
        # Add comparison period if requested
        if form.cleaned_data.get('comparison_period'):
            comparison_from = from_date - relativedelta(years=1)
            comparison_to = to_date - relativedelta(years=1)
            
            comparison_service = ProfitLossService(
                company, 
                from_date=comparison_from, 
                to_date=comparison_to
            )
            report_data['comparison'] = comparison_service.generate_report()
    
    context = {
        'company': company,
        'form': form,
        'report_data': report_data,
        'report_type': 'profit_loss'
    }
    
    return render(request, 'reports/profit_loss.html', context)


@login_required
def balance_sheet(request):
    """Balance Sheet report"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = BalanceSheetForm(company, request.GET or None)
    
    report_data = None
    if form.is_valid():
        as_of_date = form.cleaned_data['as_of_date']
        comparison_date = form.cleaned_data.get('comparison_date')
        include_zero = form.cleaned_data['include_zero_balances']
        
        service = BalanceSheetService(company, as_of_date=as_of_date)
        report_data = service.generate_report()
        
        # Add comparison data if requested
        if comparison_date:
            comparison_service = BalanceSheetService(company, as_of_date=comparison_date)
            report_data['comparison'] = comparison_service.generate_report()
        
        # Filter zero balances if not requested
        if not include_zero and report_data:
            # This would require more complex filtering logic
            pass
    
    context = {
        'company': company,
        'form': form,
        'report_data': report_data,
        'report_type': 'balance_sheet'
    }
    
    return render(request, 'reports/balance_sheet.html', context)


@login_required
def cash_flow(request):
    """Cash Flow Statement"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = CashFlowForm(company, request.GET or None)
    
    report_data = None
    if form.is_valid():
        period_type = form.cleaned_data['period_type']
        from_date = form.cleaned_data.get('from_date')
        to_date = form.cleaned_data.get('to_date')
        
        # Handle predefined periods
        if period_type != 'custom':
            from_date, to_date = get_predefined_period(period_type)
        
        try:
            service = CashFlowService(company, from_date=from_date, to_date=to_date)
            report_data = service.generate_report()
        except ValueError as e:
            messages.error(request, str(e))
    
    context = {
        'company': company,
        'form': form,
        'report_data': report_data,
        'report_type': 'cash_flow'
    }
    
    return render(request, 'reports/cash_flow.html', context)


@login_required
def account_statement(request):
    """Individual Account Statement"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = AccountStatementForm(company, request.GET or None)
    
    report_data = None
    if form.is_valid():
        account = form.cleaned_data['account']
        from_date = form.cleaned_data['from_date']
        to_date = form.cleaned_data['to_date']
        include_opening = form.cleaned_data['include_opening_balance']
        
        # Generate account statement using existing service methods
        from journal.models import JournalEntryLine
        from decimal import Decimal
        
        # Get opening balance
        opening_balance = Decimal('0.00')
        if include_opening and from_date:
            service = TrialBalanceService(company, as_of_date=from_date - timedelta(days=1))
            opening_info = service.get_account_balance(account)
            opening_balance = opening_info['balance']
        
        # Get transactions for the period
        transactions = JournalEntryLine.objects.filter(
            account=account,
            journal__company=company,
            journal__date__gte=from_date,
            journal__date__lte=to_date,
            journal__status='posted'
        ).select_related('journal').order_by('journal__date', 'journal__id', 'line_number')
        
        # Calculate running balance
        running_balance = opening_balance
        transaction_data = []
        
        for line in transactions:
            if account.account_type in ['current_assets', 'fixed_assets', 'expense']:
                # Debit balance accounts
                movement = line.debit - line.credit
            else:
                # Credit balance accounts
                movement = line.credit - line.debit
            
            running_balance += movement
            
            transaction_data.append({
                'date': line.journal.date,
                'journal_number': line.journal.narration,
                'description': line.description or line.journal.narration,
                'debit': line.debit,
                'credit': line.credit,
                'balance': running_balance
            })
        
        report_data = {
            'account': account,
            'from_date': from_date,
            'to_date': to_date,
            'opening_balance': opening_balance,
            'closing_balance': running_balance,
            'transactions': transaction_data
        }
    
    context = {
        'company': company,
        'form': form,
        'report_data': report_data,
        'report_type': 'account_statement'
    }
    
    return render(request, 'reports/account_statement.html', context)


@login_required
def export_report(request):
    """Export report to different formats"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return JsonResponse({'error': 'No company selected'}, status=400)
    
    company = get_object_or_404(Company, id=current_company_id)
    
    try:
        report_type = request.POST.get('report_type')
        export_format = request.POST.get('export_format', 'excel')
        report_data = json.loads(request.POST.get('report_data', '{}'))
        
        if export_format == 'excel':
            response = export_to_excel(report_type, report_data, company)
        elif export_format == 'pdf':
            response = export_to_pdf(report_type, report_data, company)
        elif export_format == 'csv':
            response = export_to_csv(report_type, report_data, company)
        else:
            return JsonResponse({'error': 'Unsupported export format'}, status=400)
        
        return response
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_predefined_period(period_type):
    """Helper function to calculate predefined date periods"""
    today = timezone.now().date()
    
    if period_type == 'current_month':
        from_date = today.replace(day=1)
        to_date = today
    elif period_type == 'last_month':
        last_month = today.replace(day=1) - timedelta(days=1)
        from_date = last_month.replace(day=1)
        to_date = last_month
    elif period_type == 'current_quarter':
        quarter = ((today.month - 1) // 3) + 1
        from_date = today.replace(month=(quarter - 1) * 3 + 1, day=1)
        to_date = today
    elif period_type == 'current_year':
        from_date = today.replace(month=1, day=1)
        to_date = today
    elif period_type == 'last_year':
        from_date = today.replace(year=today.year - 1, month=1, day=1)
        to_date = today.replace(year=today.year - 1, month=12, day=31)
    else:
        from_date = today.replace(day=1)
        to_date = today
    
    return from_date, to_date