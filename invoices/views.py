"""
Views for Invoice management in Daftar (دفتر)
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from .models import Invoice, InvoiceLine
from .forms import InvoiceForm, InvoiceLineFormSet, InvoiceSearchForm
from core.models import Company
from core.audit import AuditLogger, get_client_ip
from core.audit_middleware import set_current_user
from catalog.models import Material
import json


@login_required
def invoice_list(request):
    """List all invoices for current company"""
    # Get current company
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Base queryset
    invoices = Invoice.objects.filter(company=company).select_related(
        'account', 'currency', 'posted_by'
    ).order_by('-date', '-created_at')
    
    # Search and filtering
    search_form = InvoiceSearchForm(request.GET)
    if search_form.is_valid():
        search = search_form.cleaned_data.get('search')
        invoice_type = search_form.cleaned_data.get('invoice_type')
        status = search_form.cleaned_data.get('status')
        payment_method = search_form.cleaned_data.get('payment_method')
        date_from = search_form.cleaned_data.get('date_from')
        date_to = search_form.cleaned_data.get('date_to')
        
        if search:
            invoices = invoices.filter(
                Q(serial_number__icontains=search) |
                Q(account__name_ar__icontains=search) |
                Q(notes__icontains=search)
            )
        
        if invoice_type:
            invoices = invoices.filter(invoice_type=invoice_type)
            
        if status:
            invoices = invoices.filter(status=status)
            
        if payment_method:
            invoices = invoices.filter(payment_method=payment_method)
            
        if date_from:
            invoices = invoices.filter(date__gte=date_from)
            
        if date_to:
            invoices = invoices.filter(date__lte=date_to)
    
    # Pagination
    paginator = Paginator(invoices, 25)  # Show 25 invoices per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'invoices': page_obj,
        'search_form': search_form,
        'company': company,
        'total_count': invoices.count(),
    }
    
    return render(request, 'invoices/invoice_list.html', context)


@login_required
def invoice_detail(request, pk):
    """Display invoice details"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    invoice = get_object_or_404(
        Invoice,
        pk=pk,
        company=company
    )
    
    lines = invoice.lines.all().select_related('material')
    
    context = {
        'invoice': invoice,
        'lines': lines,
        'company': company,
    }
    
    return render(request, 'invoices/invoice_detail.html', context)


@login_required
def invoice_create(request):
    """Create new invoice"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    if request.method == 'POST':
        form = InvoiceForm(company, request.POST)
        formset = InvoiceLineFormSet(request.POST, company=company)
        
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    # Save invoice
                    invoice = form.save(commit=False)
                    invoice.company = company
                    # Set user context for audit logging
                    invoice = set_current_user(invoice, request.user)
                    invoice.save()
                    
                    # Log invoice creation
                    AuditLogger.log_create(
                        user=request.user,
                        model_instance=invoice,
                        company=company,
                        ip_address=get_client_ip(request)
                    )
                    
                    # Save invoice lines
                    formset.instance = invoice
                    lines = formset.save(commit=False)
                    
                    line_number = 1
                    for line in lines:
                        line.line_number = line_number
                        line = set_current_user(line, request.user)
                        line.save()
                        line_number += 1
                    
                    # Delete removed lines
                    for line in formset.deleted_objects:
                        line = set_current_user(line, request.user)
                        line.delete()
                    
                    # Recalculate invoice totals
                    invoice.calculate_totals()
                    invoice.save()
                    
                    messages.success(request, f'تم إنشاء الفاتورة رقم {invoice.serial_number} بنجاح')
                    return redirect('invoices:detail', pk=invoice.pk)
                    
            except Exception as e:
                messages.error(request, f'حدث خطأ أثناء حفظ الفاتورة: {str(e)}')
    else:
        form = InvoiceForm(company)
        formset = InvoiceLineFormSet(company=company)
    
    context = {
        'form': form,
        'formset': formset,
        'company': company,
        'action': 'create',
    }
    
    return render(request, 'invoices/invoice_form.html', context)


@login_required
def invoice_edit(request, pk):
    """Edit existing invoice"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    
    # Check if invoice can be edited
    if invoice.status == 'posted':
        messages.error(request, 'لا يمكن تعديل فاتورة مرحلة')
        return redirect('invoices:detail', pk=invoice.pk)
    
    if request.method == 'POST':
        form = InvoiceForm(company, request.POST, instance=invoice)
        formset = InvoiceLineFormSet(request.POST, instance=invoice, company=company)
        
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    # Save invoice
                    invoice = form.save()
                    
                    # Save invoice lines
                    lines = formset.save(commit=False)
                    
                    # Update line numbers
                    for i, line in enumerate(lines, 1):
                        line.line_number = i
                        line.save()
                    
                    # Delete removed lines
                    for line in formset.deleted_objects:
                        line.delete()
                    
                    # Recalculate totals
                    invoice.calculate_totals()
                    invoice.save()
                    
                    messages.success(request, f'تم تحديث الفاتورة رقم {invoice.serial_number} بنجاح')
                    return redirect('invoices:detail', pk=invoice.pk)
                    
            except Exception as e:
                messages.error(request, f'حدث خطأ أثناء تحديث الفاتورة: {str(e)}')
    else:
        form = InvoiceForm(company, instance=invoice)
        formset = InvoiceLineFormSet(instance=invoice, company=company)
    
    context = {
        'form': form,
        'formset': formset,
        'invoice': invoice,
        'company': company,
        'action': 'edit',
    }
    
    return render(request, 'invoices/invoice_form.html', context)


@login_required
def invoice_delete(request, pk):
    """Delete invoice (soft delete by setting status to cancelled)"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    
    if invoice.status == 'posted':
        messages.error(request, 'لا يمكن حذف فاتورة مرحلة')
        return redirect('invoices:detail', pk=invoice.pk)
    
    if request.method == 'POST':
        try:
            invoice.status = 'cancelled'
            invoice.save()
            messages.success(request, f'تم إلغاء الفاتورة رقم {invoice.serial_number}')
            return redirect('invoices:list')
        except Exception as e:
            messages.error(request, f'حدث خطأ أثناء إلغاء الفاتورة: {str(e)}')
    
    context = {
        'invoice': invoice,
        'company': company,
    }
    
    return render(request, 'invoices/invoice_delete.html', context)


@login_required
def invoice_post(request, pk):
    """Post invoice to create journal entries"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    
    if invoice.status != 'draft':
        messages.error(request, 'يمكن ترحيل الفواتير في حالة المسودة فقط')
        return redirect('invoices:detail', pk=invoice.pk)
    
    if request.method == 'POST':
        try:
            # Post the invoice (this will create journal entries)
            success = invoice.post_invoice(user=request.user)
            if success:
                # Log the posting action
                AuditLogger.log_post(
                    user=request.user,
                    model_instance=invoice,
                    company=company,
                    ip_address=get_client_ip(request)
                )
                messages.success(request, f'تم ترحيل الفاتورة رقم {invoice.serial_number} بنجاح')
            else:
                messages.error(request, 'فشل في ترحيل الفاتورة')
                
        except Exception as e:
            messages.error(request, f'حدث خطأ أثناء ترحيل الفاتورة: {str(e)}')
    
    return redirect('invoices:detail', pk=invoice.pk)


@login_required
def get_material_info(request):
    """AJAX endpoint to get material information"""
    material_id = request.GET.get('material_id')
    if not material_id:
        return JsonResponse({'error': 'معرف الصنف مطلوب'}, status=400)
    
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return JsonResponse({'error': 'لم يتم تحديد الشركة'}, status=400)
    
    try:
        material = Material.objects.get(
            id=material_id,
            company_id=current_company_id,
            is_active=True
        )
        
        data = {
            'price': str(material.price_default or '0.00'),
            'unit_of_measure': material.unit_of_measure,
            'current_stock': str(material.current_stock),
            'barcode': material.barcode or '',
        }
        
        return JsonResponse(data)
        
    except Material.DoesNotExist:
        return JsonResponse({'error': 'الصنف غير موجود'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)