"""
Journal Entry Services for Daftar (دفتر)

This module contains services for automatically creating journal entries
from various business transactions like invoices and receipts.
"""

from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import JournalEntry, JournalEntryLine
from accounts.models import Account, DefaultAccount


def create_invoice_journal_entry(invoice):
    """
    Create journal entry for an invoice based on its type and payment method
    
    Business Logic:
    - Cash Sale: Dr. Cash, Cr. Sales Revenue
    - Credit Sale: Dr. Accounts Receivable, Cr. Sales Revenue
    - Cash Purchase: Dr. Purchase Expense, Cr. Cash
    - Credit Purchase: Dr. Purchase Expense, Cr. Accounts Payable
    """
    
    if invoice.status != 'draft':
        raise ValidationError('يمكن ترحيل الفواتير في حالة المسودة فقط')
    
    if invoice.total_amount <= 0:
        raise ValidationError('لا يمكن ترحيل فاتورة بمبلغ صفر أو سالب')
    
    with transaction.atomic():
        # Create the journal entry
        journal_entry = JournalEntry.objects.create(
            company=invoice.company,
            date=invoice.date,
            currency=invoice.currency,
            currency_rate=invoice.currency_rate,
            narration=_get_invoice_narration(invoice),
            source_model='invoice',
            source_id=str(invoice.id)
        )
        
        # Get journal entry lines based on invoice type and payment method
        lines_data = _get_invoice_journal_lines(invoice)
        
        # Create journal entry lines
        line_number = 1
        for line_data in lines_data:
            JournalEntryLine.objects.create(
                journal=journal_entry,
                line_number=line_number,
                account=line_data['account'],
                debit=line_data['debit'],
                credit=line_data['credit'],
                description=line_data.get('description', '')
            )
            line_number += 1
        
        # Validate that the journal entry is balanced
        journal_entry.calculate_totals()
        if not journal_entry.is_balanced():
            raise ValidationError(f'القيد غير متوازن: مدين={journal_entry.total_debit}, دائن={journal_entry.total_credit}')
        
        # Post the journal entry
        journal_entry.post_entry()
        
        return journal_entry


def _get_invoice_narration(invoice):
    """Generate narration for invoice journal entry"""
    invoice_type_ar = dict(invoice.INVOICE_TYPE_CHOICES)[invoice.invoice_type]
    payment_method_ar = dict(invoice.PAYMENT_METHOD_CHOICES)[invoice.payment_method]
    
    narration = f"{invoice_type_ar} رقم {invoice.serial_number}"
    
    if invoice.account:
        narration += f" - {invoice.account.name_ar}"
    
    narration += f" ({payment_method_ar})"
    
    return narration


def _get_invoice_journal_lines(invoice):
    """
    Get journal entry lines for an invoice based on its type and payment method
    Returns list of dictionaries with account, debit, credit, and description
    """
    lines = []
    amount = invoice.total_amount
    
    # Get default accounts for the company
    default_accounts = _get_default_accounts(invoice.company)
    
    if invoice.invoice_type == 'sale':
        # Sales Invoice
        if invoice.payment_method == 'cash':
            # Cash Sale: Dr. Cash, Cr. Sales Revenue
            lines.extend([
                {
                    'account': invoice.cash_account or default_accounts['cash'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية من مبيعات - {invoice.account.name_ar}'
                },
                {
                    'account': default_accounts['sales_revenue'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'إيرادات مبيعات - {invoice.account.name_ar}'
                }
            ])
        else:
            # Credit Sale: Dr. Accounts Receivable, Cr. Sales Revenue
            lines.extend([
                {
                    'account': invoice.account,  # Customer account
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مبيعات آجلة'
                },
                {
                    'account': default_accounts['sales_revenue'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'إيرادات مبيعات - {invoice.account.name_ar}'
                }
            ])
    
    elif invoice.invoice_type == 'purchase':
        # Purchase Invoice
        if invoice.payment_method == 'cash':
            # Cash Purchase: Dr. Purchase Expense, Cr. Cash
            lines.extend([
                {
                    'account': default_accounts['purchase_expense'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مشتريات نقدية - {invoice.account.name_ar}'
                },
                {
                    'account': invoice.cash_account or default_accounts['cash'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'نقدية لمشتريات - {invoice.account.name_ar}'
                }
            ])
        else:
            # Credit Purchase: Dr. Purchase Expense, Cr. Accounts Payable
            lines.extend([
                {
                    'account': default_accounts['purchase_expense'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مشتريات آجلة - {invoice.account.name_ar}'
                },
                {
                    'account': invoice.account,  # Supplier account
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'مشتريات آجلة'
                }
            ])
    
    elif invoice.invoice_type == 'sale_return':
        # Sales Return: Reverse of sales
        if invoice.payment_method == 'cash':
            lines.extend([
                {
                    'account': default_accounts['sales_revenue'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مردود مبيعات - {invoice.account.name_ar}'
                },
                {
                    'account': invoice.cash_account or default_accounts['cash'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'نقدية مردود مبيعات - {invoice.account.name_ar}'
                }
            ])
        else:
            lines.extend([
                {
                    'account': default_accounts['sales_revenue'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مردود مبيعات - {invoice.account.name_ar}'
                },
                {
                    'account': invoice.account,  # Customer account
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'مردود مبيعات'
                }
            ])
    
    elif invoice.invoice_type == 'purchase_return':
        # Purchase Return: Reverse of purchase
        if invoice.payment_method == 'cash':
            lines.extend([
                {
                    'account': invoice.cash_account or default_accounts['cash'],
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية مردود مشتريات - {invoice.account.name_ar}'
                },
                {
                    'account': default_accounts['purchase_expense'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'مردود مشتريات - {invoice.account.name_ar}'
                }
            ])
        else:
            lines.extend([
                {
                    'account': invoice.account,  # Supplier account
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مردود مشتريات'
                },
                {
                    'account': default_accounts['purchase_expense'],
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'مردود مشتريات - {invoice.account.name_ar}'
                }
            ])
    
    elif invoice.invoice_type == 'opening_balance':
        # Opening Balance: Dr/Cr based on account type
        if invoice.account.account_type in ['asset', 'expense']:
            # Debit balance account
            lines.extend([
                {
                    'account': invoice.account,
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': 'رصيد افتتاحي'
                },
                {
                    'account': _get_opening_balance_contra_account(invoice.company),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': 'رصيد افتتاحي'
                }
            ])
        else:
            # Credit balance account (liability, equity, income)
            lines.extend([
                {
                    'account': _get_opening_balance_contra_account(invoice.company),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': 'رصيد افتتاحي'
                },
                {
                    'account': invoice.account,
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': 'رصيد افتتاحي'
                }
            ])
    
    return lines


def _get_default_accounts(company):
    """Get default accounts for the company"""
    default_accounts = {}
    
    try:
        # Get default account mappings
        mappings = DefaultAccount.objects.filter(company=company).select_related('account')
        for mapping in mappings:
            default_accounts[mapping.usage] = mapping.account
        
        # Fallback accounts if default mappings don't exist
        if 'cash' not in default_accounts:
            # Try to find a cash account
            cash_account = Account.objects.filter(
                company=company,
                name_ar__icontains='صندوق',
                is_final=True,
                is_active=True
            ).first()
            if cash_account:
                default_accounts['cash'] = cash_account
        
        if 'sales_revenue' not in default_accounts:
            # Try to find sales revenue account
            sales_account = Account.objects.filter(
                company=company,
                account_type='income',
                name_ar__icontains='مبيعات',
                is_final=True,
                is_active=True
            ).first()
            if sales_account:
                default_accounts['sales_revenue'] = sales_account
        
        if 'purchase_expense' not in default_accounts:
            # Try to find purchase expense account
            purchase_account = Account.objects.filter(
                company=company,
                account_type='expense',
                name_ar__icontains='مبيعات',
                is_final=True,
                is_active=True
            ).first()
            if purchase_account:
                default_accounts['purchase_expense'] = purchase_account
        
    except Exception:
        pass
    
    return default_accounts


def _get_opening_balance_contra_account(company):
    """Get opening balance contra account (usually retained earnings or similar)"""
    # Try to find retained earnings account
    contra_account = Account.objects.filter(
        company=company,
        account_type='equity',
        name_ar__icontains='أرباح',
        is_final=True,
        is_active=True
    ).first()
    
    if not contra_account:
        # Fallback to any equity account
        contra_account = Account.objects.filter(
            company=company,
            account_type='equity',
            is_final=True,
            is_active=True
        ).first()
    
    return contra_account


def create_receipt_journal_entry(receipt):
    """
    Create journal entry for a receipt based on its type and payment method
    
    Business Logic:
    - Payment Receipt: Dr. Cash/Bank, Cr. Accounts Receivable
    - Expense Payment: Dr. Accounts Payable, Cr. Cash/Bank
    - General Receipt: Dr. Cash/Bank, Cr. Various Account
    """
    
    if receipt.status != 'draft':
        raise ValidationError('يمكن ترحيل الإيصالات في حالة المسودة فقط')
    
    if receipt.amount <= 0:
        raise ValidationError('لا يمكن ترحيل إيصال بمبلغ صفر أو سالب')
    
    with transaction.atomic():
        # Create the journal entry
        journal_entry = JournalEntry.objects.create(
            company=receipt.company,
            date=receipt.date,
            currency=receipt.currency,
            currency_rate=receipt.currency_rate,
            narration=_get_receipt_narration(receipt),
            source_model='receipt',
            source_id=str(receipt.id)
        )
        
        # Get journal entry lines based on receipt type and payment method
        lines_data = _get_receipt_journal_lines(receipt)
        
        # Create journal entry lines
        line_number = 1
        for line_data in lines_data:
            JournalEntryLine.objects.create(
                journal=journal_entry,
                line_number=line_number,
                account=line_data['account'],
                debit=line_data['debit'],
                credit=line_data['credit'],
                description=line_data.get('description', '')
            )
            line_number += 1
        
        # Validate that the journal entry is balanced
        journal_entry.calculate_totals()
        if not journal_entry.is_balanced():
            raise ValidationError(f'القيد غير متوازن: مدين={journal_entry.total_debit}, دائن={journal_entry.total_credit}')
        
        # Post the journal entry
        journal_entry.post_entry()
        
        return journal_entry


def _get_receipt_narration(receipt):
    """Generate narration for receipt journal entry"""
    receipt_type_ar = dict(receipt.RECEIPT_TYPE_CHOICES)[receipt.receipt_type]
    payment_method_ar = dict(receipt.PAYMENT_METHOD_CHOICES)[receipt.payment_method]
    
    narration = f"{receipt_type_ar} رقم {receipt.serial_number}"
    
    if receipt.account:
        narration += f" - {receipt.account.name_ar}"
    
    narration += f" ({payment_method_ar})"
    
    if receipt.invoice:
        narration += f" - فاتورة رقم {receipt.invoice.serial_number}"
    
    return narration


def _get_receipt_journal_lines(receipt):
    """
    Get journal entry lines for a receipt based on its type and payment method
    Returns list of dictionaries with account, debit, credit, and description
    """
    lines = []
    amount = receipt.amount
    
    # Get default accounts for the company
    default_accounts = _get_default_accounts(receipt.company)
    
    if receipt.receipt_type == 'payment':
        # Payment received from customer
        if receipt.payment_method in ['cash']:
            # Cash Payment: Dr. Cash, Cr. Accounts Receivable (Customer)
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,  # Customer account
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'دفعة من العميل'
                }
            ])
        elif receipt.payment_method in ['bank', 'check', 'transfer']:
            # Bank Payment: Dr. Bank, Cr. Accounts Receivable (Customer)
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('bank', default_accounts.get('cash')),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'تحصيل بنكي من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,  # Customer account
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'دفعة من العميل'
                }
            ])
        else:
            # Other payment methods: Dr. Cash Account, Cr. Customer Account
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'تحصيل من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,  # Customer account
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'دفعة من العميل'
                }
            ])
    
    elif receipt.receipt_type == 'expense':
        # Payment made to supplier
        if receipt.payment_method in ['cash']:
            # Cash Payment: Dr. Accounts Payable (Supplier), Cr. Cash
            lines.extend([
                {
                    'account': receipt.account,  # Supplier account
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'دفعة للمورد'
                },
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'نقدية لـ {receipt.account.name_ar}'
                }
            ])
        elif receipt.payment_method in ['bank', 'check', 'transfer']:
            # Bank Payment: Dr. Accounts Payable (Supplier), Cr. Bank
            lines.extend([
                {
                    'account': receipt.account,  # Supplier account
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'دفعة للمورد'
                },
                {
                    'account': receipt.cash_account or default_accounts.get('bank', default_accounts.get('cash')),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'دفع بنكي لـ {receipt.account.name_ar}'
                }
            ])
        else:
            # Other payment methods: Dr. Supplier Account, Cr. Cash Account
            lines.extend([
                {
                    'account': receipt.account,  # Supplier account
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'دفعة للمورد'
                },
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'دفع لـ {receipt.account.name_ar}'
                }
            ])
    
    elif receipt.receipt_type == 'general':
        # General receipt - determine based on account type and amount direction
        if receipt.account.account_type in ['current_assets', 'fixed_assets']:
            # Asset account: Dr. Asset, Cr. Cash (assuming asset purchase/increase)
            lines.extend([
                {
                    'account': receipt.account,
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'زيادة في {receipt.account.name_ar}'
                },
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'نقدية لـ {receipt.account.name_ar}'
                }
            ])
        elif receipt.account.account_type in ['current_liabilities', 'long_term_liabilities']:
            # Liability account: Dr. Cash, Cr. Liability (assuming liability increase)
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'زيادة في {receipt.account.name_ar}'
                }
            ])
        elif receipt.account.account_type in ['equity']:
            # Equity account: Dr. Cash, Cr. Equity (assuming equity increase)
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'زيادة رأس المال'
                }
            ])
        elif receipt.account.account_type in ['income']:
            # Income account: Dr. Cash, Cr. Income
            lines.extend([
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'نقدية من {receipt.account.name_ar}'
                },
                {
                    'account': receipt.account,
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'إيراد'
                }
            ])
        else:
            # Expense accounts: Dr. Expense, Cr. Cash
            lines.extend([
                {
                    'account': receipt.account,
                    'debit': amount,
                    'credit': Decimal('0.00'),
                    'description': f'مصروف'
                },
                {
                    'account': receipt.cash_account or default_accounts.get('cash'),
                    'debit': Decimal('0.00'),
                    'credit': amount,
                    'description': f'نقدية لـ {receipt.account.name_ar}'
                }
            ])
    
    return lines
