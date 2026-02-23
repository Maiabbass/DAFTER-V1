from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from decimal import Decimal
from .models import Receipt, PaymentMethod
from .forms import ReceiptForm, ReceiptSearchForm
from core.models import Company
from invoices.models import Invoice
from journal.services import create_receipt_journal_entry
from core.audit import AuditLogger, get_client_ip
from core.audit_middleware import set_current_user


@login_required
def receipt_list(request):
    """List all receipts with search and filtering"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Initialize search form
    search_form = ReceiptSearchForm(company, request.GET)
    
    # Base queryset
    receipts = Receipt.objects.filter(
        company=company
    ).select_related(
        'account', 'invoice', 'currency', 'cash_account', 'posted_by'
    ).order_by('-date', '-created_at')
    
    # Apply filters
    if search_form.is_valid():
        search = search_form.cleaned_data.get('search')
        if search:
            receipts = receipts.filter(
                Q(serial_number__icontains=search) |
                Q(account__name_ar__icontains=search) |
                Q(notes__icontains=search) |
                Q(reference_number__icontains=search)
            )
        
        receipt_type = search_form.cleaned_data.get('receipt_type')
        if receipt_type:
            receipts = receipts.filter(receipt_type=receipt_type)
        
        status = search_form.cleaned_data.get('status')
        if status:
            receipts = receipts.filter(status=status)
        
        payment_method = search_form.cleaned_data.get('payment_method')
        if payment_method:
            receipts = receipts.filter(payment_method=payment_method)
        
        date_from = search_form.cleaned_data.get('date_from')
        if date_from:
            receipts = receipts.filter(date__gte=date_from)
        
        date_to = search_form.cleaned_data.get('date_to')
        if date_to:
            receipts = receipts.filter(date__lte=date_to)
        
        account = search_form.cleaned_data.get('account')
        if account:
            receipts = receipts.filter(account=account)
    
    # Pagination
    paginator = Paginator(receipts, 25)
    page_number = request.GET.get('page')
    receipts_page = paginator.get_page(page_number)
    
    context = {
        'receipts': receipts_page,
        'search_form': search_form,
        'company': company,
        'total_count': paginator.count,
    }
    
    return render(request, 'receipts/receipt_list.html', context)


@login_required
def receipt_create(request):
    """Create a new receipt"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    if request.method == 'POST':
        form = ReceiptForm(company, request.POST)
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Save receipt
                    receipt = form.save(commit=False)
                    receipt.company = company
                    
                    # Set user context for audit logging
                    receipt = set_current_user(receipt, request.user)
                    
                    # Generate serial number
                    receipt.generate_serial_number()
                    
                    # Calculate amount in base currency
                    receipt.amount_in_base = receipt.amount * receipt.currency_rate
                    
                    receipt.save()
                    
                    # Log receipt creation
                    AuditLogger.log_create(
                        user=request.user,
                        model_instance=receipt,
                        company=company,
                        ip_address=get_client_ip(request)
                    )
                    
                    # Handle posting
                    if 'save_and_post' in request.POST:
                        if receipt.post_receipt(request.user):
                            # Log the posting action
                            AuditLogger.log_post(
                                user=request.user,
                                model_instance=receipt,
                                company=company,
                                ip_address=get_client_ip(request)
                            )
                            messages.success(request, f'تم إنشاء وترحيل الإيصال رقم {receipt.serial_number} بنجاح')
                        else:
                            messages.warning(request, f'تم إنشاء الإيصال رقم {receipt.serial_number} ولكن فشل الترحيل')
                    else:
                        messages.success(request, f'تم إنشاء الإيصال رقم {receipt.serial_number} بنجاح')
                    
                    return redirect('receipts:detail', pk=receipt.pk)
                    
            except Exception as e:
                messages.error(request, f'حدث خطأ أثناء حفظ الإيصال: {str(e)}')
    else:
        form = ReceiptForm(company)
    
    context = {
        'form': form,
        'company': company,
        'action': 'create',
    }
    
    return render(request, 'receipts/receipt_form.html', context)


@login_required
def receipt_detail(request, pk):
    """Display receipt details"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    receipt = get_object_or_404(
        Receipt.objects.select_related('account', 'invoice', 'currency', 'cash_account', 'posted_by'),
        pk=pk,
        company=company
    )
    
    context = {
        'receipt': receipt,
        'company': company,
    }
    
    return render(request, 'receipts/receipt_detail.html', context)


@login_required
def receipt_edit(request, pk):
    """Edit an existing receipt"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    receipt = get_object_or_404(Receipt, pk=pk, company=company)
    
    # Check if receipt can be edited
    if receipt.status == 'posted':
        messages.error(request, 'لا يمكن تعديل إيصال مرحل')
        return redirect('receipts:detail', pk=receipt.pk)
    
    if request.method == 'POST':
        form = ReceiptForm(company, request.POST, instance=receipt)
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Save receipt
                    receipt = form.save()
                    
                    # Recalculate amount in base currency
                    receipt.amount_in_base = receipt.amount * receipt.currency_rate
                    receipt.save()
                    
                    # Handle posting
                    if 'save_and_post' in request.POST:
                        if receipt.post_receipt(request.user):
                            messages.success(request, f'تم تحديث وترحيل الإيصال رقم {receipt.serial_number} بنجاح')
                        else:
                            messages.warning(request, f'تم تحديث الإيصال رقم {receipt.serial_number} ولكن فشل الترحيل')
                    else:
                        messages.success(request, f'تم تحديث الإيصال رقم {receipt.serial_number} بنجاح')
                    
                    return redirect('receipts:detail', pk=receipt.pk)
                    
            except Exception as e:
                messages.error(request, f'حدث خطأ أثناء تحديث الإيصال: {str(e)}')
    else:
        form = ReceiptForm(company, instance=receipt)
    
    context = {
        'form': form,
        'receipt': receipt,
        'company': company,
        'action': 'edit',
    }
    
    return render(request, 'receipts/receipt_form.html', context)


@login_required
def receipt_delete(request, pk):
    """Delete (cancel) a receipt"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    receipt = get_object_or_404(Receipt, pk=pk, company=company)
    
    # Check if receipt can be deleted
    if receipt.status == 'posted':
        messages.error(request, 'لا يمكن حذف إيصال مرحل')
        return redirect('receipts:detail', pk=receipt.pk)
    
    if request.method == 'POST':
        try:
            # Change status to cancelled instead of deleting
            receipt.status = 'cancelled'
            receipt.save()
            
            messages.success(request, f'تم إلغاء الإيصال رقم {receipt.serial_number}')
            return redirect('receipts:list')
            
        except Exception as e:
            messages.error(request, f'حدث خطأ أثناء إلغاء الإيصال: {str(e)}')
            return redirect('receipts:detail', pk=receipt.pk)
    
    context = {
        'receipt': receipt,
        'company': company,
    }
    
    return render(request, 'receipts/receipt_delete.html', context)


@login_required
def receipt_post(request, pk):
    """Post a receipt (create journal entries)"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    receipt = get_object_or_404(Receipt, pk=pk, company=company)
    
    if request.method == 'POST':
        if receipt.status != 'draft':
            messages.error(request, 'يمكن ترحيل الإيصالات في حالة المسودة فقط')
        else:
            if receipt.post_receipt(request.user):
                messages.success(request, f'تم ترحيل الإيصال رقم {receipt.serial_number} بنجاح')
            else:
                messages.error(request, 'فشل ترحيل الإيصال')
    
    return redirect('receipts:detail', pk=receipt.pk)


@login_required
def invoice_lookup(request):
    """AJAX view to lookup invoice details"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return JsonResponse({'error': 'No company selected'}, status=400)
    
    invoice_id = request.GET.get('invoice_id')
    if not invoice_id:
        return JsonResponse({'error': 'Invoice ID required'}, status=400)
    
    try:
        company = get_object_or_404(Company, id=current_company_id)
        invoice = get_object_or_404(Invoice, pk=invoice_id, company=company)
        
        return JsonResponse({
            'account_id': invoice.account.id,
            'account_name': invoice.account.name_ar,
            'total_amount': float(invoice.total_amount),
            'paid_amount': float(invoice.paid_amount),
            'remaining_amount': float(invoice.remaining_amount),
            'currency_id': invoice.currency.id,
            'currency_symbol': invoice.currency.symbol,
        })
        
    except Invoice.DoesNotExist:
        return JsonResponse({'error': 'Invoice not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)