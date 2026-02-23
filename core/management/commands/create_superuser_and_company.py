"""
Management command to create a superuser and initial company setup
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from core.models import Company, Currency, UserProfile, CompanyUser


class Command(BaseCommand):
    help = 'Create superuser and initial company setup for Daftar'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Superuser username (email)',
            required=False
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Superuser email',
            required=False
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Superuser password',
            required=False
        )
        parser.add_argument(
            '--company-name',
            type=str,
            help='Initial company name',
            required=False
        )
        parser.add_argument(
            '--company-code',
            type=str,
            help='Initial company code',
            required=False
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 إعداد نظام دفتر - إنشاء المسؤول والشركة الافتراضية')
        )

        # Get user input if not provided
        username = options.get('username') or input('البريد الإلكتروني للمسؤول: ')
        email = options.get('email') or username
        password = options.get('password') or input('كلمة المرور: ')
        company_name = options.get('company_name') or input('اسم الشركة: ') or 'الشركة الرئيسية'
        company_code = options.get('company_code') or input('رمز الشركة (4 أحرف): ') or 'MAIN'

        try:
            # Create default currency (US Dollar)
            currency_usd, created = Currency.objects.get_or_create(
                code='USD',
                defaults={
                    'name_ar': 'دولار أمريكي',
                    'symbol': '$',
                    'rate_to_base': 1.000000  # Base currency
                }
            )
            
            if created:
                self.stdout.write(f'✅ تم إنشاء العملة الافتراضية: {currency_usd.name_ar}')
            else:
                self.stdout.write(f'📋 العملة الافتراضية موجودة: {currency_usd.name_ar}')

            # Create Syrian Pound currency
            currency_syp, created = Currency.objects.get_or_create(
                code='SYP',
                defaults={
                    'name_ar': 'ليرة سورية',
                    'symbol': 'ل.س',
                    'rate_to_base': 0.000396  # Approximate USD to SYP rate (1 USD = 2520 SYP)
                }
            )
            
            if created:
                self.stdout.write(f'✅ تم إنشاء عملة: {currency_syp.name_ar}')
            else:
                self.stdout.write(f'📋 العملة موجودة: {currency_syp.name_ar}')

            # Create Saudi Riyal currency
            currency_sar, created = Currency.objects.get_or_create(
                code='SAR',
                defaults={
                    'name_ar': 'ريال سعودي',
                    'symbol': 'ريال',
                    'rate_to_base': 0.266667  # Approximate USD to SAR rate (1 USD = 3.75 SAR)
                }
            )
            
            if created:
                self.stdout.write(f'✅ تم إنشاء عملة: {currency_sar.name_ar}')

            # Create company
            company, created = Company.objects.get_or_create(
                code=company_code[:4].upper(),
                defaults={
                    'name': company_name,
                    'currency_default': currency_usd,
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(f'✅ تم إنشاء الشركة: {company.name} ({company.code})')
            else:
                self.stdout.write(f'📋 الشركة موجودة: {company.name} ({company.code})')

            # Create superuser
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'is_staff': True,
                    'is_superuser': True,
                    'is_active': True,
                    'first_name': 'مدير',
                    'last_name': 'النظام'
                }
            )
            
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(f'✅ تم إنشاء المسؤول: {user.username}')
            else:
                # Update password if user exists
                user.set_password(password)
                user.save()
                self.stdout.write(f'📋 المسؤول موجود (تم تحديث كلمة المرور): {user.username}')

            # Create user profile
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'role': 'admin',
                    'default_company': company,
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write('✅ تم إنشاء ملف المسؤول')
            else:
                profile.default_company = company
                profile.save()
                self.stdout.write('📋 تم تحديث ملف المسؤول')

            # Associate user with company
            company_user, created = CompanyUser.objects.get_or_create(
                user=user,
                company=company,
                defaults={'is_active': True}
            )
            
            if created:
                self.stdout.write('✅ تم ربط المسؤول بالشركة')

            # Success message
            self.stdout.write('\n' + '='*60)
            self.stdout.write(self.style.SUCCESS('🎉 تم إعداد النظام بنجاح!'))
            self.stdout.write('\n📊 معلومات تسجيل الدخول:')
            self.stdout.write(f'   البريد الإلكتروني: {user.username}')
            self.stdout.write(f'   كلمة المرور: {password}')
            self.stdout.write(f'\n🏢 الشركة الافتراضية: {company.name} ({company.code})')
            self.stdout.write(f'💰 العملة الافتراضية: {currency_usd.name_ar}')
            self.stdout.write('\n🚀 يمكنك الآن تشغيل الخادم والوصول إلى لوحة الإدارة:')
            self.stdout.write('   python manage.py runserver')
            self.stdout.write('   http://localhost:8000/admin/')
            self.stdout.write('='*60)

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ حدث خطأ أثناء الإعداد: {str(e)}')
            )
            raise e
