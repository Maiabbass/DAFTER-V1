"""
Forms for Daftar (دفتر) authentication system
"""

import random
import string
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from .models import EmailOTP, UserProfile


class EmailSignupForm(forms.Form):
    """Form for user signup with email"""
    email = forms.EmailField(
        label='البريد الإلكتروني',
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل بريدك الإلكتروني',
            'dir': 'ltr'
        })
    )
    first_name = forms.CharField(
        label='الاسم الأول',
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'الاسم الأول'
        })
    )
    last_name = forms.CharField(
        label='اسم العائلة',
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'اسم العائلة'
        })
    )
    password1 = forms.CharField(
        label='كلمة المرور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل كلمة المرور',
            'dir': 'ltr'
        }),
        min_length=8
    )
    password2 = forms.CharField(
        label='تأكيد كلمة المرور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'أكد كلمة المرور',
            'dir': 'ltr'
        })
    )

    def clean_email(self):
        """Check if email already exists"""
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('هذا البريد الإلكتروني مسجل مسبقاً')
        return email

    def clean(self):
        """Validate password confirmation"""
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('كلمات المرور غير متطابقة')
        
        return cleaned_data

    def save(self):
        """Create user and send OTP"""
        email = self.cleaned_data['email']
        first_name = self.cleaned_data['first_name']
        last_name = self.cleaned_data['last_name']
        password = self.cleaned_data['password1']
        
        # Create inactive user
        user = User.objects.create_user(
            username=email,
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=password,
            is_active=False  # Will be activated after OTP verification
        )
        
        # Create user profile
        UserProfile.objects.create(user=user)
        
        # Generate and send OTP
        self.send_otp(email, user)
        
        return user

    def send_otp(self, email, user):
        """Generate and send OTP to email"""
        # Generate 6-digit OTP
        otp_code = ''.join(random.choices(string.digits, k=6))
        
        # Set expiration time
        expires_at = timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
        
        # Delete any existing OTPs for this email
        EmailOTP.objects.filter(email=email, is_verified=False).delete()
        
        # Create new OTP
        otp_obj = EmailOTP.objects.create(
            email=email,
            otp_code=otp_code,
            expires_at=expires_at,
            user=user
        )
        
        # Send email (implement actual email sending)
        from django.core.mail import send_mail
        from django.template.loader import render_to_string
        
        subject = 'رمز التحقق - دفتر'
        message = render_to_string('auth/otp_email.html', {
            'otp_code': otp_code,
            'user': user,
            'expires_minutes': settings.OTP_EXPIRY_MINUTES
        })
        
        send_mail(
            subject=subject,
            message=f'رمز التحقق الخاص بك: {otp_code}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            html_message=message,
            fail_silently=False
        )


class EmailLoginForm(forms.Form):
    """Form for user login with email"""
    email = forms.EmailField(
        label='البريد الإلكتروني',
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل بريدك الإلكتروني',
            'dir': 'ltr'
        })
    )
    password = forms.CharField(
        label='كلمة المرور',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'أدخل كلمة المرور',
            'dir': 'ltr'
        })
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        """Authenticate user"""
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')
        
        if email and password:
            # Try to authenticate using email as username
            self.user_cache = authenticate(
                self.request,
                username=email,
                password=password
            )
            
            if self.user_cache is None:
                raise forms.ValidationError('البريد الإلكتروني أو كلمة المرور غير صحيحة')
            elif not self.user_cache.is_active:
                # Send new OTP for inactive users
                self.send_otp(email)
                raise forms.ValidationError(
                    'حسابك غير مفعل. تم إرسال رمز تحقق جديد إلى بريدك الإلكتروني.'
                )
        
        return self.cleaned_data

    def send_otp(self, email):
        """Send OTP for login verification"""
        try:
            user = User.objects.get(email=email)
            form = EmailSignupForm()
            form.send_otp(email, user)
        except User.DoesNotExist:
            pass  # Don't reveal if email exists

    def get_user(self):
        return self.user_cache


class OTPVerificationForm(forms.Form):
    """Form for OTP verification"""
    email = forms.EmailField(widget=forms.HiddenInput())
    otp_code = forms.CharField(
        label='رمز التحقق',
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control text-center',
            'placeholder': '000000',
            'maxlength': '6',
            'style': 'font-size: 24px; letter-spacing: 5px;',
            'dir': 'ltr'
        })
    )

    def clean(self):
        """Verify OTP"""
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        otp_code = cleaned_data.get('otp_code')
        
        if email and otp_code:
            try:
                otp_obj = EmailOTP.objects.get(
                    email=email,
                    otp_code=otp_code,
                    is_verified=False
                )
                
                if otp_obj.is_expired():
                    raise forms.ValidationError('انتهت صلاحية رمز التحقق')
                
                # Mark as verified
                otp_obj.verify()
                
                # Activate user if this is signup verification
                if otp_obj.user and not otp_obj.user.is_active:
                    otp_obj.user.is_active = True
                    otp_obj.user.save()
                    
            except EmailOTP.DoesNotExist:
                raise forms.ValidationError('رمز التحقق غير صحيح')
        
        return cleaned_data


class CompanySelectionForm(forms.Form):
    """Form for selecting company after login"""
    company = forms.ModelChoiceField(
        queryset=None,
        label='اختر الشركة',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Get companies for this user
        if user.is_superuser:
            from .models import Company
            self.fields['company'].queryset = Company.objects.filter(is_active=True)
        else:
            from .models import CompanyUser, Company
            # Get company IDs that user has access to and are active
            company_ids = CompanyUser.objects.filter(
                user=user,
                is_active=True,
                company__is_active=True
            ).values_list('company_id', flat=True)
            
            # Create proper QuerySet for the form field
            self.fields['company'].queryset = Company.objects.filter(
                id__in=company_ids,
                is_active=True
            )
