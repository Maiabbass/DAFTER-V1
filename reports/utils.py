"""
Utility functions for exporting financial reports in Daftar (دفتر)
"""

import io
from datetime import datetime
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.conf import settings
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import csv


def export_to_excel(report_type, report_data, company):
    """Export financial report to Excel format"""
    
    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    
    # Set RTL for Arabic
    ws.sheet_view.rightToLeft = True
    
    # Define styles
    title_font = Font(name='Arial', size=16, bold=True)
    header_font = Font(name='Arial', size=12, bold=True)
    normal_font = Font(name='Arial', size=10)
    
    title_alignment = Alignment(horizontal='center', vertical='center')
    header_alignment = Alignment(horizontal='center', vertical='center')
    number_alignment = Alignment(horizontal='right')
    
    header_fill = PatternFill(start_color='E6E6FA', end_color='E6E6FA', fill_type='solid')
    
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    row = 1
    
    # Company header
    ws.cell(row=row, column=1, value=company.name)
    ws.cell(row=row, column=1).font = title_font
    ws.cell(row=row, column=1).alignment = title_alignment
    row += 1
    
    # Report title
    report_title = report_data.get('report_title', 'تقرير مالي')
    ws.cell(row=row, column=1, value=report_title)
    ws.cell(row=row, column=1).font = header_font
    ws.cell(row=row, column=1).alignment = title_alignment
    row += 1
    
    # Date information
    if 'as_of_date' in report_data:
        ws.cell(row=row, column=1, value=f"كما في تاريخ: {report_data['as_of_date']}")
        ws.cell(row=row, column=1).font = normal_font
        row += 1
    elif 'from_date' in report_data and 'to_date' in report_data:
        ws.cell(row=row, column=1, value=f"من {report_data['from_date']} إلى {report_data['to_date']}")
        ws.cell(row=row, column=1).font = normal_font
        row += 1
    
    row += 1  # Empty row
    
    # Generate content based on report type
    if report_type == 'trial_balance':
        row = export_trial_balance_to_excel(ws, report_data, row, header_font, normal_font, header_fill, border, header_alignment, number_alignment)
    elif report_type == 'profit_loss':
        row = export_profit_loss_to_excel(ws, report_data, row, header_font, normal_font, header_fill, border, header_alignment, number_alignment)
    elif report_type == 'balance_sheet':
        row = export_balance_sheet_to_excel(ws, report_data, row, header_font, normal_font, header_fill, border, header_alignment, number_alignment)
    elif report_type == 'cash_flow':
        row = export_cash_flow_to_excel(ws, report_data, row, header_font, normal_font, header_fill, border, header_alignment, number_alignment)
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save to response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    
    filename = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response


def export_trial_balance_to_excel(ws, report_data, start_row, header_font, normal_font, header_fill, border, header_alignment, number_alignment):
    """Export trial balance specific data to Excel"""
    
    row = start_row
    
    # Headers
    headers = ['رمز الحساب', 'اسم الحساب', 'مدين', 'دائن']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = header_font
        cell.alignment = header_alignment
        cell.fill = header_fill
        cell.border = border
    
    row += 1
    
    # Data rows
    for account_data in report_data.get('accounts', []):
        ws.cell(row=row, column=1, value=account_data['account_code']).border = border
        ws.cell(row=row, column=2, value=account_data['account_name']).border = border
        
        debit_cell = ws.cell(row=row, column=3, value=float(account_data['debit']))
        debit_cell.alignment = number_alignment
        debit_cell.border = border
        debit_cell.number_format = '#,##0.00'
        
        credit_cell = ws.cell(row=row, column=4, value=float(account_data['credit']))
        credit_cell.alignment = number_alignment
        credit_cell.border = border
        credit_cell.number_format = '#,##0.00'
        
        row += 1
    
    # Totals
    row += 1
    ws.cell(row=row, column=1, value='الإجمالي').font = header_font
    ws.cell(row=row, column=1).border = border
    
    total_debit = ws.cell(row=row, column=3, value=float(report_data.get('total_debits', 0)))
    total_debit.font = header_font
    total_debit.alignment = number_alignment
    total_debit.border = border
    total_debit.number_format = '#,##0.00'
    
    total_credit = ws.cell(row=row, column=4, value=float(report_data.get('total_credits', 0)))
    total_credit.font = header_font
    total_credit.alignment = number_alignment
    total_credit.border = border
    total_credit.number_format = '#,##0.00'
    
    return row + 1


def export_profit_loss_to_excel(ws, report_data, start_row, header_font, normal_font, header_fill, border, header_alignment, number_alignment):
    """Export profit and loss specific data to Excel"""
    
    row = start_row
    
    # Income section
    ws.cell(row=row, column=1, value='الإيرادات').font = header_font
    row += 1
    
    for income_data in report_data.get('income_accounts', []):
        ws.cell(row=row, column=1, value=income_data['account_name'])
        amount_cell = ws.cell(row=row, column=2, value=float(income_data['amount']))
        amount_cell.alignment = number_alignment
        amount_cell.number_format = '#,##0.00'
        row += 1
    
    # Total income
    ws.cell(row=row, column=1, value='إجمالي الإيرادات').font = header_font
    total_income_cell = ws.cell(row=row, column=2, value=float(report_data.get('total_income', 0)))
    total_income_cell.font = header_font
    total_income_cell.alignment = number_alignment
    total_income_cell.number_format = '#,##0.00'
    row += 2
    
    # Expenses section
    ws.cell(row=row, column=1, value='المصروفات').font = header_font
    row += 1
    
    for expense_data in report_data.get('expense_accounts', []):
        ws.cell(row=row, column=1, value=expense_data['account_name'])
        amount_cell = ws.cell(row=row, column=2, value=float(expense_data['amount']))
        amount_cell.alignment = number_alignment
        amount_cell.number_format = '#,##0.00'
        row += 1
    
    # Total expenses
    ws.cell(row=row, column=1, value='إجمالي المصروفات').font = header_font
    total_expense_cell = ws.cell(row=row, column=2, value=float(report_data.get('total_expenses', 0)))
    total_expense_cell.font = header_font
    total_expense_cell.alignment = number_alignment
    total_expense_cell.number_format = '#,##0.00'
    row += 2
    
    # Net income
    net_income_label = 'صافي الربح' if report_data.get('is_profit', True) else 'صافي الخسارة'
    ws.cell(row=row, column=1, value=net_income_label).font = header_font
    net_income_cell = ws.cell(row=row, column=2, value=float(report_data.get('net_income', 0)))
    net_income_cell.font = header_font
    net_income_cell.alignment = number_alignment
    net_income_cell.number_format = '#,##0.00'
    
    return row + 1


def export_balance_sheet_to_excel(ws, report_data, start_row, header_font, normal_font, header_fill, border, header_alignment, number_alignment):
    """Export balance sheet specific data to Excel"""
    
    row = start_row
    
    # Assets section
    ws.cell(row=row, column=1, value='الأصول').font = header_font
    row += 1
    
    # Current assets
    ws.cell(row=row, column=1, value='الأصول المتداولة').font = header_font
    row += 1
    
    for asset in report_data.get('assets', {}).get('current_assets', []):
        ws.cell(row=row, column=1, value=asset['account_name'])
        amount_cell = ws.cell(row=row, column=2, value=float(asset['amount']))
        amount_cell.alignment = number_alignment
        amount_cell.number_format = '#,##0.00'
        row += 1
    
    # Total current assets
    ws.cell(row=row, column=1, value='إجمالي الأصول المتداولة').font = header_font
    current_assets_cell = ws.cell(row=row, column=2, value=float(report_data.get('total_current_assets', 0)))
    current_assets_cell.font = header_font
    current_assets_cell.alignment = number_alignment
    current_assets_cell.number_format = '#,##0.00'
    row += 2
    
    # Fixed assets
    ws.cell(row=row, column=1, value='الأصول الثابتة').font = header_font
    row += 1
    
    for asset in report_data.get('assets', {}).get('fixed_assets', []):
        ws.cell(row=row, column=1, value=asset['account_name'])
        amount_cell = ws.cell(row=row, column=2, value=float(asset['amount']))
        amount_cell.alignment = number_alignment
        amount_cell.number_format = '#,##0.00'
        row += 1
    
    # Total assets
    ws.cell(row=row, column=1, value='إجمالي الأصول').font = header_font
    total_assets_cell = ws.cell(row=row, column=2, value=float(report_data.get('total_assets', 0)))
    total_assets_cell.font = header_font
    total_assets_cell.alignment = number_alignment
    total_assets_cell.number_format = '#,##0.00'
    row += 3
    
    # Liabilities and Equity
    ws.cell(row=row, column=1, value='الخصوم وحقوق الملكية').font = header_font
    row += 1
    
    # ... continue with liabilities and equity sections similar to assets
    
    return row + 1


def export_cash_flow_to_excel(ws, report_data, start_row, header_font, normal_font, header_fill, border, header_alignment, number_alignment):
    """Export cash flow specific data to Excel"""
    
    row = start_row
    
    # Operating activities
    ws.cell(row=row, column=1, value='الأنشطة التشغيلية').font = header_font
    row += 1
    
    for operation in report_data.get('operations', []):
        ws.cell(row=row, column=1, value=operation['description'])
        amount_cell = ws.cell(row=row, column=2, value=float(operation['amount']))
        amount_cell.alignment = number_alignment
        amount_cell.number_format = '#,##0.00'
        row += 1
    
    # Net operating cash flow
    ws.cell(row=row, column=1, value='صافي التدفق النقدي من الأنشطة التشغيلية').font = header_font
    ops_total_cell = ws.cell(row=row, column=2, value=float(report_data.get('total_operations', 0)))
    ops_total_cell.font = header_font
    ops_total_cell.alignment = number_alignment
    ops_total_cell.number_format = '#,##0.00'
    row += 2
    
    # Net change in cash
    ws.cell(row=row, column=1, value='صافي التغير في النقدية').font = header_font
    net_change_cell = ws.cell(row=row, column=2, value=float(report_data.get('net_cash_change', 0)))
    net_change_cell.font = header_font
    net_change_cell.alignment = number_alignment
    net_change_cell.number_format = '#,##0.00'
    
    return row + 1


def export_to_csv(report_type, report_data, company):
    """Export financial report to CSV format"""
    
    response = HttpResponse(content_type='text/csv')
    filename = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Set UTF-8 BOM for proper Arabic display in Excel
    response.write('\ufeff')
    
    writer = csv.writer(response)
    
    # Header rows
    writer.writerow([company.name])
    writer.writerow([report_data.get('report_title', 'تقرير مالي')])
    
    if 'as_of_date' in report_data:
        writer.writerow([f"كما في تاريخ: {report_data['as_of_date']}"])
    elif 'from_date' in report_data and 'to_date' in report_data:
        writer.writerow([f"من {report_data['from_date']} إلى {report_data['to_date']}"])
    
    writer.writerow([])  # Empty row
    
    # Content based on report type
    if report_type == 'trial_balance':
        writer.writerow(['رمز الحساب', 'اسم الحساب', 'مدين', 'دائن'])
        for account_data in report_data.get('accounts', []):
            writer.writerow([
                account_data['account_code'],
                account_data['account_name'],
                account_data['debit'],
                account_data['credit']
            ])
        writer.writerow(['الإجمالي', '', report_data.get('total_debits', 0), report_data.get('total_credits', 0)])
    
    # Add other report types as needed
    
    return response


def export_to_pdf(report_type, report_data, company):
    """Export financial report to PDF format"""
    
    # This is a placeholder - you would need to implement PDF generation
    # using libraries like reportlab, weasyprint, or django-weasyprint
    
    response = HttpResponse(content_type='application/pdf')
    filename = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # For now, return a simple text response
    response.write(b'PDF export not yet implemented')
    
    return response
