"""
Management command to seed demo data for Daftar
"""

from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.models import User
from core.models import Company, Currency
from accounts.models import Account, DefaultAccount
from catalog.models import Material, MaterialCategory


class Command(BaseCommand):
    help = 'Seed demo data for Daftar accounting system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--company',
            type=str,
            help='Company code to seed data for',
            required=True
        )

    @transaction.atomic
    def handle(self, *args, **options):
        company_code = options['company']
        
        try:
            company = Company.objects.get(code=company_code)
        except Company.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'❌ الشركة برمز {company_code} غير موجودة')
            )
            return

        self.stdout.write(
            self.style.SUCCESS(f'🌱 بدء تعبئة البيانات التجريبية للشركة: {company.name}')
        )

        try:
            # Create chart of accounts
            self.create_accounts(company)
            
            # Create material categories
            self.create_material_categories(company)
            
            # Create materials
            self.create_materials(company)
            
            # Create default account mappings
            self.create_default_accounts(company)

            self.stdout.write('\n' + '='*60)
            self.stdout.write(self.style.SUCCESS('🎉 تم إنشاء البيانات التجريبية بنجاح!'))
            self.stdout.write(f'🏢 الشركة: {company.name}')
            self.stdout.write(f'📊 تم إنشاء {Account.objects.filter(company=company).count()} حساب')
            self.stdout.write(f'📦 تم إنشاء {Material.objects.filter(company=company).count()} صنف')
            self.stdout.write('='*60)

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ حدث خطأ أثناء إنشاء البيانات: {str(e)}')
            )
            raise e

    def create_accounts(self, company):
        """Create chart of accounts"""
        self.stdout.write('📊 إنشاء دليل الحسابات...')
        
        accounts_data = [
            # Assets (الأصول)
            ('1', 'الأصول', None, 'asset', False),
            ('1.1', 'الأصول المتداولة', '1', 'asset', False),
            ('1.1.01', 'الصندوق', '1.1', 'asset', True),
            ('1.1.02', 'البنك - الراجحي', '1.1', 'asset', True),
            ('1.1.03', 'البنك - الأهلي', '1.1', 'asset', True),
            ('1.1.10', 'العملاء', '1.1', 'asset', False),
            ('1.1.10.01', 'عميل - شركة الشرق', '1.1.10', 'asset', True),
            ('1.1.10.02', 'عميل - مؤسسة النور', '1.1.10', 'asset', True),
            ('1.1.20', 'المخزون', '1.1', 'asset', True),
            
            # Liabilities (الخصوم)
            ('2', 'الخصوم', None, 'liability', False),
            ('2.1', 'الخصوم المتداولة', '2', 'liability', False),
            ('2.1.10', 'الموردين', '2.1', 'liability', False),
            ('2.1.10.01', 'مورد - شركة التقنية', '2.1.10', 'liability', True),
            ('2.1.10.02', 'مورد - مؤسسة الجودة', '2.1.10', 'liability', True),
            ('2.1.20', 'مصروفات مستحقة', '2.1', 'liability', True),
            
            # Equity (حقوق الملكية)
            ('3', 'حقوق الملكية', None, 'equity', False),
            ('3.1', 'رأس المال', '3', 'equity', True),
            ('3.2', 'الأرباح المحتجزة', '3', 'equity', True),
            
            # Income (الإيرادات)
            ('4', 'الإيرادات', None, 'income', False),
            ('4.1', 'إيرادات المبيعات', '4', 'income', True),
            ('4.2', 'إيرادات أخرى', '4', 'income', True),
            
            # Expenses (المصروفات)
            ('5', 'المصروفات', None, 'expense', False),
            ('5.1', 'تكلفة المبيعات', '5', 'expense', True),
            ('5.2', 'مصروفات التشغيل', '5', 'expense', False),
            ('5.2.01', 'الرواتب والأجور', '5.2', 'expense', True),
            ('5.2.02', 'الإيجار', '5.2', 'expense', True),
            ('5.2.03', 'الكهرباء والماء', '5.2', 'expense', True),
            ('5.2.04', 'الاتصالات', '5.2', 'expense', True),
            ('5.2.05', 'الصيانة', '5.2', 'expense', True),
        ]
        
        created_accounts = {}
        
        for code, name, parent_code, account_type, is_final in accounts_data:
            parent = created_accounts.get(parent_code) if parent_code else None
            
            account, created = Account.objects.get_or_create(
                company=company,
                code=code,
                defaults={
                    'name_ar': name,
                    'parent': parent,
                    'account_type': account_type,
                    'is_final': is_final,
                    'is_active': True
                }
            )
            
            created_accounts[code] = account
            
            if created:
                self.stdout.write(f'  ✅ {code} - {name}')

    def create_material_categories(self, company):
        """Create material categories"""
        self.stdout.write('📦 إنشاء فئات الأصناف...')
        
        categories_data = [
            ('الإلكترونيات', 'أجهزة إلكترونية ومعدات تقنية'),
            ('الأثاث والمفروشات', 'أثاث مكتبي ومنزلي'),
            ('القرطاسية', 'مستلزمات مكتبية وقرطاسية'),
            ('المواد الغذائية', 'منتجات غذائية ومشروبات'),
        ]
        
        for name, description in categories_data:
            category, created = MaterialCategory.objects.get_or_create(
                company=company,
                name_ar=name,
                defaults={
                    'description': description,
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(f'  ✅ فئة: {name}')

    def create_materials(self, company):
        """Create sample materials"""
        self.stdout.write('🏷️ إنشاء الأصناف...')
        
        # Get categories
        electronics = MaterialCategory.objects.get(company=company, name_ar='الإلكترونيات')
        furniture = MaterialCategory.objects.get(company=company, name_ar='الأثاث والمفروشات')
        stationery = MaterialCategory.objects.get(company=company, name_ar='القرطاسية')
        
        # Get USD currency (base currency)
        usd_currency = Currency.objects.get(code='USD')
        
        materials_data = [
            # Electronics
            ('LAPTOP001', '7891234567890', 'لابتوب Dell Inspiron 15', electronics, Decimal('2500.00'), 'قطعة'),
            ('MOUSE001', '7891234567891', 'ماوس لاسلكي Logitech', electronics, Decimal('85.00'), 'قطعة'),
            ('KEYB001', '7891234567892', 'كيبورد ميكانيكي', electronics, Decimal('350.00'), 'قطعة'),
            
            # Furniture
            ('DESK001', '7891234567893', 'مكتب خشبي 120x60', furniture, Decimal('800.00'), 'قطعة'),
            ('CHAIR001', '7891234567894', 'كرسي مكتب مريح', furniture, Decimal('650.00'), 'قطعة'),
            
            # Stationery
            ('PEN001', '7891234567895', 'أقلام حبر جاف - عبوة 12', stationery, Decimal('15.00'), 'عبوة'),
            ('PAPER001', '7891234567896', 'ورق A4 - 500 ورقة', stationery, Decimal('25.00'), 'رزمة'),
            ('FILE001', '7891234567897', 'ملف حفظ بلاستيك', stationery, Decimal('8.50'), 'قطعة'),
        ]
        
        for sku, barcode, name, category, price, unit in materials_data:
            material, created = Material.objects.get_or_create(
                company=company,
                sku=sku,
                defaults={
                    'barcode': barcode,
                    'name_ar': name,
                    'category': category,
                    'price_default': price,
                    'currency': usd_currency,
                    'unit_of_measure': unit,
                    'material_type': 'product',
                    'track_inventory': True,
                    'current_stock': Decimal('100.000'),
                    'minimum_stock': Decimal('10.000'),
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(f'  ✅ {sku} - {name}')

    def create_default_accounts(self, company):
        """Create default account mappings"""
        self.stdout.write('🔗 إنشاء ربط الحسابات الافتراضية...')
        
        # Get accounts
        cash_account = Account.objects.get(company=company, code='1.1.01')
        sales_revenue = Account.objects.get(company=company, code='4.1')
        cost_of_sales = Account.objects.get(company=company, code='5.1')
        customers = Account.objects.get(company=company, code='1.1.10')
        suppliers = Account.objects.get(company=company, code='2.1.10')
        
        default_accounts_data = [
            ('cash', cash_account),
            ('sales_revenue', sales_revenue),
            ('purchase_expense', cost_of_sales),
            ('accounts_receivable', customers),
            ('accounts_payable', suppliers),
        ]
        
        for usage, account in default_accounts_data:
            default_account, created = DefaultAccount.objects.get_or_create(
                company=company,
                usage=usage,
                defaults={'account': account}
            )
            
            if created:
                usage_display = dict(DefaultAccount.ACCOUNT_USAGE_CHOICES)[usage]
                self.stdout.write(f'  ✅ {usage_display} → {account.name_ar}')
