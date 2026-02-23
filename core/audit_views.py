"""
Audit Log Views for Daftar (دفتر)
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.contrib import messages
from django.utils import timezone
import json
import csv
import io
from datetime import timedelta

from .models import AuditLog, Company
from .audit_forms import AuditLogFilterForm, UserActivityForm, ObjectHistoryForm, AuditLogExportForm
from .audit import AuditQueryService, get_client_ip


@login_required
@staff_member_required
def audit_log_index(request):
    """Audit logs dashboard"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Get recent activity stats
    today = timezone.now().date()
    last_7_days = timezone.now() - timedelta(days=7)
    last_30_days = timezone.now() - timedelta(days=30)
    
    stats = {
        'today_count': AuditLog.objects.filter(
            company=company,
            timestamp__date=today
        ).count(),
        'week_count': AuditLog.objects.filter(
            company=company,
            timestamp__gte=last_7_days
        ).count(),
        'month_count': AuditLog.objects.filter(
            company=company,
            timestamp__gte=last_30_days
        ).count(),
        'total_count': AuditLog.objects.filter(company=company).count()
    }
    
    # Get recent actions
    recent_actions = AuditLog.objects.filter(
        company=company
    ).select_related('performed_by').order_by('-timestamp')[:10]
    
    # Get action distribution
    action_stats = AuditLog.objects.filter(
        company=company,
        timestamp__gte=last_30_days
    ).values('action').annotate(count=Count('action')).order_by('-count')
    
    # Get model distribution
    model_stats = AuditLog.objects.filter(
        company=company,
        timestamp__gte=last_30_days
    ).values('model_name').annotate(count=Count('model_name')).order_by('-count')[:5]
    
    context = {
        'company': company,
        'stats': stats,
        'recent_actions': recent_actions,
        'action_stats': action_stats,
        'model_stats': model_stats,
    }
    
    return render(request, 'core/audit/index.html', context)


@login_required
@staff_member_required
def audit_log_list(request):
    """List audit logs with filtering"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    # Initialize filter form
    filter_form = AuditLogFilterForm(company, request.GET or None)
    
    # Base queryset
    audit_logs = AuditLog.objects.filter(
        company=company
    ).select_related('performed_by').order_by('-timestamp')
    
    # Apply filters
    if filter_form.is_valid():
        search = filter_form.cleaned_data.get('search')
        if search:
            audit_logs = audit_logs.filter(
                Q(performed_by__username__icontains=search) |
                Q(performed_by__first_name__icontains=search) |
                Q(performed_by__last_name__icontains=search) |
                Q(model_name__icontains=search) |
                Q(object_id__icontains=search)
            )
        
        action = filter_form.cleaned_data.get('action')
        if action:
            audit_logs = audit_logs.filter(action=action)
        
        model_name = filter_form.cleaned_data.get('model_name')
        if model_name:
            audit_logs = audit_logs.filter(model_name=model_name)
        
        performed_by = filter_form.cleaned_data.get('performed_by')
        if performed_by:
            audit_logs = audit_logs.filter(performed_by=performed_by)
        
        ip_address = filter_form.cleaned_data.get('ip_address')
        if ip_address:
            audit_logs = audit_logs.filter(ip_address=ip_address)
        
        # Date filtering
        date_from, date_to = filter_form.get_date_range()
        if date_from and date_to:
            audit_logs = audit_logs.filter(
                timestamp__gte=date_from,
                timestamp__lte=date_to
            )
    
    # Pagination
    paginator = Paginator(audit_logs, 50)
    page_number = request.GET.get('page')
    audit_logs_page = paginator.get_page(page_number)
    
    context = {
        'company': company,
        'audit_logs': audit_logs_page,
        'filter_form': filter_form,
        'total_count': paginator.count,
    }
    
    return render(request, 'core/audit/list.html', context)


@login_required
@staff_member_required
def audit_log_detail(request, log_id):
    """View audit log details"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    audit_log = get_object_or_404(
        AuditLog.objects.select_related('performed_by'),
        id=log_id,
        company=company
    )
    
    # Parse changes JSON if it exists
    changes_data = None
    if audit_log.changes:
        try:
            changes_data = json.dumps(audit_log.changes, indent=2, ensure_ascii=False)
        except Exception:
            changes_data = str(audit_log.changes)
    
    context = {
        'company': company,
        'audit_log': audit_log,
        'changes_data': changes_data,
    }
    
    return render(request, 'core/audit/detail.html', context)


@login_required
@staff_member_required
def user_activity(request):
    """View user activity"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = UserActivityForm(company, request.GET or None)
    
    activity_logs = None
    user_stats = None
    
    if form.is_valid():
        user = form.cleaned_data['user']
        days = form.cleaned_data['days']
        
        activity_logs = AuditQueryService.get_user_activity(
            user=user,
            company=company,
            days=days
        )
        
        # Get user statistics
        total_actions = activity_logs.count()
        action_breakdown = activity_logs.values('action').annotate(
            count=Count('action')
        ).order_by('-count')
        
        user_stats = {
            'total_actions': total_actions,
            'action_breakdown': action_breakdown,
            'first_activity': activity_logs.last().timestamp if total_actions > 0 else None,
            'last_activity': activity_logs.first().timestamp if total_actions > 0 else None,
        }
    
    # Pagination for activity logs
    if activity_logs:
        paginator = Paginator(activity_logs, 25)
        page_number = request.GET.get('page')
        activity_logs = paginator.get_page(page_number)
    
    context = {
        'company': company,
        'form': form,
        'activity_logs': activity_logs,
        'user_stats': user_stats,
    }
    
    return render(request, 'core/audit/user_activity.html', context)


@login_required
@staff_member_required
def object_history(request):
    """View object history"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    form = ObjectHistoryForm(request.GET or None)
    
    history_logs = None
    object_info = None
    
    if form.is_valid():
        model_name = form.cleaned_data['model_name']
        object_id = form.cleaned_data['object_id']
        
        history_logs = AuditLog.objects.filter(
            company=company,
            model_name=model_name,
            object_id=object_id
        ).select_related('performed_by').order_by('-timestamp')
        
        if history_logs.exists():
            object_info = {
                'model_name': model_name,
                'object_id': object_id,
                'total_changes': history_logs.count(),
                'first_recorded': history_logs.last().timestamp,
                'last_modified': history_logs.first().timestamp,
            }
    
    # Pagination
    if history_logs:
        paginator = Paginator(history_logs, 25)
        page_number = request.GET.get('page')
        history_logs = paginator.get_page(page_number)
    
    context = {
        'company': company,
        'form': form,
        'history_logs': history_logs,
        'object_info': object_info,
    }
    
    return render(request, 'core/audit/object_history.html', context)


@login_required
@staff_member_required
def security_events(request):
    """View security-related events"""
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    company = get_object_or_404(Company, id=current_company_id)
    
    days = int(request.GET.get('days', 7))
    security_logs = AuditQueryService.get_security_events(company, days=days)
    
    # Pagination
    paginator = Paginator(security_logs, 25)
    page_number = request.GET.get('page')
    security_logs_page = paginator.get_page(page_number)
    
    context = {
        'company': company,
        'security_logs': security_logs_page,
        'days': days,
        'total_count': paginator.count,
    }
    
    return render(request, 'core/audit/security_events.html', context)


@login_required
@staff_member_required
def export_audit_logs(request):
    """Export audit logs"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return JsonResponse({'error': 'No company selected'}, status=400)
    
    company = get_object_or_404(Company, id=current_company_id)
    
    try:
        # Get filters from session or form
        filter_data = json.loads(request.POST.get('filters', '{}'))
        export_format = request.POST.get('export_format', 'excel')
        include_details = request.POST.get('include_details') == 'on'
        include_ip = request.POST.get('include_ip_addresses') == 'on'
        
        # Apply same filtering logic as list view
        audit_logs = AuditLog.objects.filter(company=company).select_related('performed_by')
        
        # Apply filters based on filter_data
        # ... (implement filtering based on filter_data)
        
        if export_format == 'csv':
            response = _export_audit_logs_csv(audit_logs, include_details, include_ip)
        elif export_format == 'excel':
            response = _export_audit_logs_excel(audit_logs, include_details, include_ip)
        else:
            return JsonResponse({'error': 'Invalid export format'}, status=400)
        
        return response
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def _export_audit_logs_csv(audit_logs, include_details=True, include_ip=True):
    """Export audit logs to CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    # Set UTF-8 BOM for Arabic support
    response.write('\ufeff')
    
    writer = csv.writer(response)
    
    # Headers
    headers = ['التاريخ والوقت', 'المستخدم', 'الإجراء', 'النموذج', 'معرف الكائن']
    if include_ip:
        headers.append('عنوان IP')
    if include_details:
        headers.append('التفاصيل')
    
    writer.writerow(headers)
    
    # Data
    for log in audit_logs:
        row = [
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.performed_by.get_full_name() if log.performed_by else 'مجهول',
            log.get_action_display(),
            log.model_name,
            log.object_id
        ]
        
        if include_ip:
            row.append(log.ip_address or '')
        
        if include_details:
            changes_str = json.dumps(log.changes, ensure_ascii=False) if log.changes else ''
            row.append(changes_str)
        
        writer.writerow(row)
    
    return response


def _export_audit_logs_excel(audit_logs, include_details=True, include_ip=True):
    """Export audit logs to Excel"""
    # This would require openpyxl implementation similar to reports
    # For now, return CSV
    return _export_audit_logs_csv(audit_logs, include_details, include_ip)
