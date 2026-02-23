"""
Views for Daftar (دفتر) authentication and core functionality
"""

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from .forms import EmailSignupForm, EmailLoginForm, OTPVerificationForm, CompanySelectionForm
from .models import CompanyUser


@csrf_protect
@never_cache
def signup_view(request):
    """User signup view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = EmailSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'تم إنشاء حسابك بنجاح! تم إرسال رمز التحقق إلى بريدك الإلكتروني.')
            return redirect('auth:verify_otp', email=user.email)
    else:
        form = EmailSignupForm()
    
    return render(request, 'auth/signup.html', {'form': form})


@csrf_protect
@never_cache
def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    
    if request.method == 'POST':
        form = EmailLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'مرحباً {user.get_full_name()}!')
            
            # Redirect to company selection or dashboard
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            else:
                return redirect('core:select_company')
    else:
        form = EmailLoginForm()
    
    return render(request, 'auth/login.html', {'form': form})


@csrf_protect
@never_cache
def verify_otp_view(request, email=None):
    """OTP verification view"""
    if not email:
        return redirect('auth:login')
    
    if request.method == 'POST':
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            messages.success(request, 'تم التحقق من بريدك الإلكتروني بنجاح!')
            return redirect('auth:login')
    else:
        form = OTPVerificationForm(initial={'email': email})
    
    return render(request, 'auth/verify_otp.html', {
        'form': form,
        'email': email
    })


@csrf_protect
@never_cache
def resend_otp_view(request):
    """Resend OTP view"""
    if request.method == 'POST':
        email = request.POST.get('email')
        if email:
            try:
                from django.contrib.auth.models import User
                user = User.objects.get(email=email)
                form = EmailSignupForm()
                form.send_otp(email, user)
                messages.success(request, 'تم إرسال رمز تحقق جديد إلى بريدك الإلكتروني.')
            except User.DoesNotExist:
                messages.error(request, 'البريد الإلكتروني غير موجود.')
    
    return redirect('auth:login')


@login_required
def select_company_view(request):
    """Company selection view"""
    if request.method == 'POST':
        form = CompanySelectionForm(request.user, request.POST)
        if form.is_valid():
            company = form.cleaned_data['company']
            
            # Store company in session
            request.session['current_company_id'] = company.id
            request.session['current_company_name'] = company.name
            
            messages.success(request, f'تم اختيار شركة {company.name}')
            return redirect('dashboard:index')
    else:
        form = CompanySelectionForm(request.user)
    
    # Check if user has only one company
    if form.fields['company'].queryset.count() == 1:
        company = form.fields['company'].queryset.first()
        request.session['current_company_id'] = company.id
        request.session['current_company_name'] = company.name
        return redirect('dashboard:index')
    
    return render(request, 'core/select_company.html', {'form': form})


@login_required
def switch_company_view(request, company_id):
    """Switch to different company"""
    from .models import Company
    
    try:
        if request.user.is_superuser:
            company = Company.objects.get(id=company_id, is_active=True)
        else:
            # Check if user has access to this company
            company_user = CompanyUser.objects.get(
                user=request.user,
                company_id=company_id,
                is_active=True
            )
            company = company_user.company
            if not company.is_active:
                raise Company.DoesNotExist
        
        # Update session
        request.session['current_company_id'] = company.id
        request.session['current_company_name'] = company.name
        
        messages.success(request, f'تم التبديل إلى شركة {company.name}')
        
    except (Company.DoesNotExist, CompanyUser.DoesNotExist):
        messages.error(request, 'لا يمكن الوصول إلى هذه الشركة')
    
    return redirect('dashboard:index')


def logout_view(request):
    """User logout view"""
    logout(request)
    messages.success(request, 'تم تسجيل خروجك بنجاح')
    return redirect('auth:login')


@login_required
def dashboard_view(request):
    """Main dashboard view"""
    from .models import Company
    
    # Get current company
    current_company_id = request.session.get('current_company_id')
    if not current_company_id:
        return redirect('core:select_company')
    
    try:
        current_company = Company.objects.get(id=current_company_id)
    except Company.DoesNotExist:
        messages.error(request, 'الشركة المحددة غير موجودة')
        return redirect('core:select_company')
    
    # Dashboard data will be implemented later
    context = {
        'current_company': current_company,
        'stats': {
            'total_invoices': 0,
            'total_receipts': 0,
            'total_accounts': 0,
            'total_materials': 0,
        }
    }
    
    return render(request, 'dashboard/index.html', context)