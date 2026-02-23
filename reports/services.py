"""
Financial Reports Services for Daftar (دفتر)

This module provides services for generating financial reports including:
- Trial Balance
- Profit & Loss Statement (Income Statement)
- Balance Sheet
- Cash Flow Statement
"""

from decimal import Decimal
from datetime import datetime, date
from django.db.models import Sum, Q
from django.utils import timezone
from accounts.models import Account
from journal.models import JournalEntry, JournalEntryLine
from core.models import Company


class ReportService:
    """Base service class for financial reports"""
    
    def __init__(self, company, as_of_date=None, from_date=None, to_date=None):
        self.company = company
        self.as_of_date = as_of_date or timezone.now().date()
        self.from_date = from_date
        self.to_date = to_date or self.as_of_date
        
    def get_account_balance(self, account, as_of_date=None):
        """Get account balance as of specific date"""
        if as_of_date is None:
            as_of_date = self.as_of_date
            
        # Get all journal entry lines for this account up to the date
        lines = JournalEntryLine.objects.filter(
            account=account,
            journal__company=self.company,
            journal__date__lte=as_of_date,
            journal__status='posted'
        ).aggregate(
            total_debit=Sum('debit') or Decimal('0.00'),
            total_credit=Sum('credit') or Decimal('0.00')
        )
        
        debit_total = lines['total_debit'] or Decimal('0.00')
        credit_total = lines['total_credit'] or Decimal('0.00')
        
        # Calculate balance based on account type
        if account.account_type in ['current_assets', 'fixed_assets', 'expense']:
            # Debit balance accounts
            balance = debit_total - credit_total
        else:
            # Credit balance accounts (liabilities, equity, income)
            balance = credit_total - debit_total
            
        return {
            'debit': debit_total,
            'credit': credit_total,
            'balance': balance
        }
    
    def get_period_activity(self, account, from_date, to_date):
        """Get account activity for a specific period"""
        lines = JournalEntryLine.objects.filter(
            account=account,
            journal__company=self.company,
            journal__date__gte=from_date,
            journal__date__lte=to_date,
            journal__status='posted'
        ).aggregate(
            period_debit=Sum('debit') or Decimal('0.00'),
            period_credit=Sum('credit') or Decimal('0.00')
        )
        
        return {
            'debit': lines['period_debit'] or Decimal('0.00'),
            'credit': lines['period_credit'] or Decimal('0.00'),
            'net': (lines['period_debit'] or Decimal('0.00')) - (lines['period_credit'] or Decimal('0.00'))
        }


class TrialBalanceService(ReportService):
    """Service for generating Trial Balance reports"""
    
    def generate_report(self):
        """Generate trial balance report"""
        accounts = Account.objects.filter(
            company=self.company,
            is_active=True,
            is_final=True
        ).order_by('code')
        
        report_data = []
        total_debits = Decimal('0.00')
        total_credits = Decimal('0.00')
        
        for account in accounts:
            balance_info = self.get_account_balance(account)
            
            # Skip accounts with zero balance unless requested otherwise
            if balance_info['debit'] == 0 and balance_info['credit'] == 0:
                continue
                
            report_data.append({
                'account': account,
                'account_code': account.code,
                'account_name': account.name_ar,
                'debit': balance_info['debit'],
                'credit': balance_info['credit'],
                'balance': balance_info['balance']
            })
            
            total_debits += balance_info['debit']
            total_credits += balance_info['credit']
        
        return {
            'report_title': 'ميزان المراجعة',
            'company': self.company,
            'as_of_date': self.as_of_date,
            'accounts': report_data,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'is_balanced': total_debits == total_credits,
            'difference': total_debits - total_credits
        }


class ProfitLossService(ReportService):
    """Service for generating Profit & Loss (Income Statement) reports"""
    
    def generate_report(self):
        """Generate profit and loss statement"""
        # Get income and expense accounts
        income_accounts = Account.objects.filter(
            company=self.company,
            account_type='income',
            is_active=True,
            is_final=True
        ).order_by('code')
        
        expense_accounts = Account.objects.filter(
            company=self.company,
            account_type='expense',
            is_active=True,
            is_final=True
        ).order_by('code')
        
        # Calculate period activity
        income_data = []
        total_income = Decimal('0.00')
        
        for account in income_accounts:
            if self.from_date:
                activity = self.get_period_activity(account, self.from_date, self.to_date)
                amount = activity['credit'] - activity['debit']  # Income is normally credit
            else:
                balance_info = self.get_account_balance(account)
                amount = balance_info['balance']
            
            if amount != 0:
                income_data.append({
                    'account': account,
                    'account_code': account.code,
                    'account_name': account.name_ar,
                    'amount': abs(amount)  # Show positive for income
                })
                total_income += abs(amount)
        
        expense_data = []
        total_expenses = Decimal('0.00')
        
        for account in expense_accounts:
            if self.from_date:
                activity = self.get_period_activity(account, self.from_date, self.to_date)
                amount = activity['debit'] - activity['credit']  # Expenses are normally debit
            else:
                balance_info = self.get_account_balance(account)
                amount = balance_info['balance']
            
            if amount != 0:
                expense_data.append({
                    'account': account,
                    'account_code': account.code,
                    'account_name': account.name_ar,
                    'amount': abs(amount)  # Show positive for expenses
                })
                total_expenses += abs(amount)
        
        net_income = total_income - total_expenses
        
        return {
            'report_title': 'قائمة الدخل',
            'company': self.company,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'income_accounts': income_data,
            'expense_accounts': expense_data,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'net_income': net_income,
            'is_profit': net_income >= 0
        }


class BalanceSheetService(ReportService):
    """Service for generating Balance Sheet reports"""
    
    def generate_report(self):
        """Generate balance sheet report"""
        # Get accounts by type
        asset_accounts = Account.objects.filter(
            company=self.company,
            account_type__in=['current_assets', 'fixed_assets'],
            is_active=True,
            is_final=True
        ).order_by('account_type', 'code')
        
        liability_accounts = Account.objects.filter(
            company=self.company,
            account_type__in=['current_liabilities', 'long_term_liabilities'],
            is_active=True,
            is_final=True
        ).order_by('account_type', 'code')
        
        equity_accounts = Account.objects.filter(
            company=self.company,
            account_type='equity',
            is_active=True,
            is_final=True
        ).order_by('code')
        
        # Process assets
        assets_data = {
            'current_assets': [],
            'fixed_assets': []
        }
        total_current_assets = Decimal('0.00')
        total_fixed_assets = Decimal('0.00')
        
        for account in asset_accounts:
            balance_info = self.get_account_balance(account)
            if balance_info['balance'] != 0:
                asset_data = {
                    'account': account,
                    'account_code': account.code,
                    'account_name': account.name_ar,
                    'amount': balance_info['balance']
                }
                
                if account.account_type == 'current_assets':
                    assets_data['current_assets'].append(asset_data)
                    total_current_assets += balance_info['balance']
                else:
                    assets_data['fixed_assets'].append(asset_data)
                    total_fixed_assets += balance_info['balance']
        
        total_assets = total_current_assets + total_fixed_assets
        
        # Process liabilities
        liabilities_data = {
            'current_liabilities': [],
            'long_term_liabilities': []
        }
        total_current_liabilities = Decimal('0.00')
        total_long_term_liabilities = Decimal('0.00')
        
        for account in liability_accounts:
            balance_info = self.get_account_balance(account)
            if balance_info['balance'] != 0:
                liability_data = {
                    'account': account,
                    'account_code': account.code,
                    'account_name': account.name_ar,
                    'amount': abs(balance_info['balance'])  # Show as positive
                }
                
                if account.account_type == 'current_liabilities':
                    liabilities_data['current_liabilities'].append(liability_data)
                    total_current_liabilities += abs(balance_info['balance'])
                else:
                    liabilities_data['long_term_liabilities'].append(liability_data)
                    total_long_term_liabilities += abs(balance_info['balance'])
        
        total_liabilities = total_current_liabilities + total_long_term_liabilities
        
        # Process equity
        equity_data = []
        total_equity = Decimal('0.00')
        
        for account in equity_accounts:
            balance_info = self.get_account_balance(account)
            if balance_info['balance'] != 0:
                equity_data.append({
                    'account': account,
                    'account_code': account.code,
                    'account_name': account.name_ar,
                    'amount': abs(balance_info['balance'])  # Show as positive
                })
                total_equity += abs(balance_info['balance'])
        
        # Add retained earnings (net income)
        pl_service = ProfitLossService(self.company, self.as_of_date, None, self.as_of_date)
        pl_report = pl_service.generate_report()
        retained_earnings = pl_report['net_income']
        
        if retained_earnings != 0:
            equity_data.append({
                'account': None,
                'account_code': '99999',
                'account_name': 'الأرباح المحتجزة',
                'amount': retained_earnings
            })
            total_equity += retained_earnings
        
        total_liabilities_equity = total_liabilities + total_equity
        
        return {
            'report_title': 'الميزانية العمومية',
            'company': self.company,
            'as_of_date': self.as_of_date,
            'assets': assets_data,
            'liabilities': liabilities_data,
            'equity': equity_data,
            'total_current_assets': total_current_assets,
            'total_fixed_assets': total_fixed_assets,
            'total_assets': total_assets,
            'total_current_liabilities': total_current_liabilities,
            'total_long_term_liabilities': total_long_term_liabilities,
            'total_liabilities': total_liabilities,
            'total_equity': total_equity,
            'total_liabilities_equity': total_liabilities_equity,
            'is_balanced': abs(total_assets - total_liabilities_equity) < Decimal('0.01')
        }


class CashFlowService(ReportService):
    """Service for generating Cash Flow Statement reports"""
    
    def generate_report(self):
        """Generate cash flow statement"""
        if not self.from_date:
            raise ValueError("Cash Flow Statement requires from_date and to_date")
        
        # Get cash and bank accounts
        cash_accounts = Account.objects.filter(
            company=self.company,
            account_type__in=['cash', 'bank'],
            is_active=True,
            is_final=True
        ).order_by('code')
        
        # Calculate cash flow from operations (simplified)
        # This is a basic implementation - can be enhanced with indirect method
        
        operations_data = []
        investing_data = []
        financing_data = []
        
        total_operations = Decimal('0.00')
        total_investing = Decimal('0.00')
        total_financing = Decimal('0.00')
        
        # Cash from operations - primarily from income statement accounts
        income_accounts = Account.objects.filter(
            company=self.company,
            account_type='income',
            is_active=True,
            is_final=True
        )
        
        expense_accounts = Account.objects.filter(
            company=self.company,
            account_type='expense',
            is_active=True,
            is_final=True
        )
        
        # Operating cash flows
        for account in income_accounts:
            activity = self.get_period_activity(account, self.from_date, self.to_date)
            cash_effect = activity['credit'] - activity['debit']
            if cash_effect != 0:
                operations_data.append({
                    'description': account.name_ar,
                    'amount': cash_effect
                })
                total_operations += cash_effect
        
        for account in expense_accounts:
            activity = self.get_period_activity(account, self.from_date, self.to_date)
            cash_effect = -(activity['debit'] - activity['credit'])  # Negative for cash outflow
            if cash_effect != 0:
                operations_data.append({
                    'description': account.name_ar,
                    'amount': cash_effect
                })
                total_operations += cash_effect
        
        # Calculate beginning and ending cash balances
        beginning_cash = Decimal('0.00')
        ending_cash = Decimal('0.00')
        
        for account in cash_accounts:
            # Beginning balance (as of from_date - 1 day)
            begin_date = self.from_date - timezone.timedelta(days=1)
            begin_balance = self.get_account_balance(account, begin_date)
            beginning_cash += begin_balance['balance']
            
            # Ending balance
            end_balance = self.get_account_balance(account, self.to_date)
            ending_cash += end_balance['balance']
        
        net_cash_change = ending_cash - beginning_cash
        
        return {
            'report_title': 'قائمة التدفقات النقدية',
            'company': self.company,
            'from_date': self.from_date,
            'to_date': self.to_date,
            'operations': operations_data,
            'investing': investing_data,
            'financing': financing_data,
            'total_operations': total_operations,
            'total_investing': total_investing,
            'total_financing': total_financing,
            'net_cash_change': net_cash_change,
            'beginning_cash': beginning_cash,
            'ending_cash': ending_cash
        }
