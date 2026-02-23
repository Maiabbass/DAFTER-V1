# دفتر (Daftar) - Multi-Company Accounting Platform

<div align="center">

![Daftar Logo](https://via.placeholder.com/200x100/2563eb/ffffff?text=دفتر)

**نظام محاسبة شامل متعدد الشركات باللغة العربية**

[![Django](https://img.shields.io/badge/Django-4.2+-green.svg)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0+-orange.svg)](https://www.mysql.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

## 📋 نظرة عامة

دفتر هو نظام محاسبة شامل مصمم للشركات العربية، يدعم إدارة عدة شركات في نظام واحد مع واجهة عربية كاملة وتخطيط RTL. النظام مبني على Django ويوفر جميع الوظائف المحاسبية الأساسية مع إمكانية التوسع.

## ✨ المميزات الرئيسية

### 💼 إدارة متعددة الشركات
- دعم عدة شركات في قاعدة بيانات واحدة
- فصل كامل للبيانات بين الشركات
- تبديل سهل بين الشركات للمستخدمين

### 📊 النظام المحاسبي
- **دليل الحسابات**: هيكل هرمي مرن للحسابات
- **قيود اليومية**: إنشاء وترحيل القيود المحاسبية
- **الفواتير**: فواتير المبيعات، المشتريات، والمردودات
- **الإيصالات**: إدارة المدفوعات والمقبوضات
- **التقارير المالية**: ميزان المراجعة، الميزانية العمومية، قائمة الدخل

### 💰 إدارة العملات
- دعم عملات متعددة
- أسعار صرف تاريخية
- تحويل تلقائي للعملة الأساسية

### 📦 إدارة المخزون
- كتالوج المواد والأصناف
- تتبع المخزون
- فئات الأصناف
- تاريخ الأسعار

### 🔒 الأمان والمراجعة
- تسجيل دخول بـ OTP عبر البريد الإلكتروني
- سجل مراجعة شامل لجميع العمليات
- أدوار مستخدمين (مدير/مستخدم)
- حماية البيانات بين الشركات

### 🤖 جاهزية الذكاء الاصطناعي
- خدمة تحليل التقارير (قابلة للتطوير)
- واجهة جاهزة لدمج نماذج اللغة الكبيرة (LLM)
- تحليل إحصائي أساسي

## 🛠️ متطلبات النظام

### البرمجيات المطلوبة
- Python 3.11 أو أحدث
- MySQL 8.0 أو أحدث
- Git

### المكتبات المطلوبة
```txt
Django>=4.2.0,<5.0
mysqlclient>=2.2.0
python-decouple>=3.8
Pillow>=10.0.0
openpyxl>=3.1.0
django-extensions>=3.2.0
django-crispy-forms>=2.0
crispy-bootstrap5>=0.7
pytz>=2023.3
```

## 🚀 دليل التثبيت

### 1. استنساخ المشروع
```bash
git clone https://github.com/yourusername/daftar.git
cd daftar
```

### 2. إعداد البيئة الافتراضية
```bash
python -m venv venv

# في Windows
venv\Scripts\activate

# في Linux/Mac
source venv/bin/activate
```

### 3. تثبيت المتطلبات
```bash
pip install -r requirements.txt
```

### 4. إعداد قاعدة البيانات

#### إنشاء قاعدة البيانات في MySQL
```sql
CREATE DATABASE daftar_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'daftar_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON daftar_db.* TO 'daftar_user'@'localhost';
FLUSH PRIVILEGES;
```

#### إعداد متغيرات البيئة
انسخ ملف `env.example` إلى `.env` وقم بتعديل القيم:

```bash
cp env.example .env
```

قم بتعديل ملف `.env`:
```env
# إعدادات Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# إعدادات قاعدة البيانات
DB_NAME=daftar_db
DB_USER=daftar_user
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=3306

# إعدادات البريد الإلكتروني
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourcompany.com

# المنطقة الزمنية
TIME_ZONE=Asia/Riyadh

# إعدادات OTP
OTP_EXPIRY_MINUTES=10
```

### 5. تطبيق الترحيلات
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. إنشاء المسؤول والشركة الافتراضية
```bash
python manage.py create_superuser_and_company
```

### 7. تعبئة البيانات التجريبية (اختياري)
```bash
python manage.py seed_demo_data --company=MAIN
```

### 8. تشغيل الخادم
```bash
python manage.py runserver
```

**ملاحظة مهمة**: النظام مُعد للاستخدام فوراً! البريد الإلكتروني للـ OTP سيُطبع في وحدة التحكم أثناء التطوير، لذا لا حاجة لإعداد Gmail.

## 📱 الوصول للنظام

- **الواجهة الرئيسية**: http://localhost:8000/
- **لوحة الإدارة**: http://localhost:8000/admin/

### 🧪 اختبار النظام
1. **المدير الافتراضي**: admin@test.com / admin123
2. **إنشاء حساب جديد**: اذهب لـ /auth/signup/ وسجل حساب جديد
3. **رمز التحقق**: ستجد الرمز مطبوع في وحدة التحكم (Terminal)
4. **استكشاف النظام**: جرب الواجهة العربية والبيانات التجريبية

## 📧 إعداد البريد الإلكتروني

### Gmail
1. فعل المصادقة الثنائية على حسابك
2. أنشئ كلمة مرور تطبيق
3. استخدم كلمة مرور التطبيق في `EMAIL_HOST_PASSWORD`

### خوادم البريد الأخرى
قم بتعديل الإعدادات في ملف `.env`:
```env
EMAIL_HOST=smtp.yourprovider.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@yourprovider.com
EMAIL_HOST_PASSWORD=your-password
```

## 🏗️ هيكل المشروع

```
daftar/
├── daftar/                 # إعدادات المشروع الرئيسية
├── core/                   # التطبيق الأساسي (الشركات، المستخدمين، العملات)
├── accounts/               # دليل الحسابات
├── catalog/                # كتالوج الأصناف والمواد
├── invoices/              # فواتير المبيعات والمشتريات
├── receipts/              # إيصالات الدفع والاستلام
├── journal/               # قيود اليومية
├── reports/               # التقارير المالية
├── analysis/              # تحليل التقارير (جاهز للذكاء الاصطناعي)
├── templates/             # قوالب HTML
├── static/                # ملفات CSS/JS/صور
├── media/                 # ملفات المستخدمين المرفوعة
└── logs/                  # ملفات السجلات
```

## 🔧 الأوامر المفيدة

### إنشاء مسؤول وشركة
```bash
python manage.py create_superuser_and_company \
    --username admin@company.com \
    --password securepassword \
    --company-name "شركتي" \
    --company-code COMP
```

### تعبئة بيانات تجريبية
```bash
python manage.py seed_demo_data --company COMP
```

### جمع الملفات الثابتة (للإنتاج)
```bash
python manage.py collectstatic
```

### إنشاء ترحيلات جديدة
```bash
python manage.py makemigrations
python manage.py migrate
```

## 🤖 دمج الذكاء الاصطناعي

النظام جاهز لدمج نماذج اللغة الكبيرة لتحليل التقارير المالية:

### تفعيل التحليل بالذكاء الاصطناعي
في ملف `.env`:
```env
ENABLE_LLM_ANALYSIS=True
LLM_PROVIDER=openai  # أو anthropic, gemini
LLM_API_KEY=your-api-key
```

### إضافة مزود جديد
1. أنشئ ملف في `analysis/providers/your_provider.py`
2. نفذ واجهة `BaseLLMProvider`
3. أضف المزود في إعدادات `analysis/services.py`

## 📊 التقارير المتاحة

- **ميزان المراجعة**: عرض أرصدة جميع الحسابات
- **الميزانية العمومية**: الأصول والخصوم وحقوق الملكية
- **قائمة الدخل**: الإيرادات والمصروفات والربح
- **التدفق النقدي**: حركة النقدية الواردة والصادرة
- **كشف حساب**: تفاصيل حساب محدد
- **حركة الأصناف**: تقرير حركة المخزون

جميع التقارير قابلة للتصدير إلى Excel.

## 🔒 الأمان

- تشفير كلمات المرور باستخدام Django PBKDF2
- حماية CSRF على جميع النماذج
- تسجيل دخول آمن بـ OTP
- فصل كامل للبيانات بين الشركات
- سجل مراجعة شامل للعمليات المهمة

## 🛠️ التطوير والمساهمة

### إعداد بيئة التطوير
```bash
# تثبيت أدوات التطوير الإضافية
pip install -r requirements-dev.txt  # إذا كان متوفراً

# تشغيل الاختبارات
python manage.py test

# فحص جودة الكود
flake8 .
```

### إرشادات المساهمة
1. Fork المشروع
2. أنشئ فرع جديد للميزة (`git checkout -b feature/amazing-feature`)
3. Commit التغييرات (`git commit -m 'Add amazing feature'`)
4. Push إلى الفرع (`git push origin feature/amazing-feature`)
5. أنشئ Pull Request

## 🐛 الأخطاء الشائعة وحلولها

### خطأ اتصال قاعدة البيانات
```bash
# تأكد من تشغيل MySQL
sudo systemctl start mysql  # Linux
net start mysql             # Windows

# تحقق من صحة بيانات الاتصال في .env
```

### خطأ في إرسال البريد الإلكتروني
```bash
# للتطوير، استخدم Console backend
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

### خطأ في الأذونات
```bash
# تأكد من أن المستخدم مرتبط بشركة
python manage.py shell
>>> from core.models import CompanyUser
>>> CompanyUser.objects.filter(user__username='username')
```

## 📄 الترخيص

هذا المشروع مرخص تحت رخصة MIT - انظر ملف [LICENSE](LICENSE) للتفاصيل.

## 📞 الدعم والتواصل

- 📧 البريد الإلكتروني: support@daftar.com
- 🐛 الإبلاغ عن الأخطاء: [GitHub Issues](https://github.com/yourusername/daftar/issues)
- 📖 التوثيق: [Documentation](https://docs.daftar.com)

## 🙏 الشكر والتقدير

- [Django](https://www.djangoproject.com/) - إطار العمل الرئيسي
- [Bootstrap](https://getbootstrap.com/) - واجهة المستخدم
- [Font Awesome](https://fontawesome.com/) - الأيقونات

---

<div align="center">
صنع بـ ❤️ للشركات العربية
</div>
