# Daftar System Design Document

## Overview

Daftar (دفتر) is a multi-company accounting platform built with Django, designed specifically for Arabic-speaking businesses. The system implements a single-schema multi-tenant architecture with complete data isolation between companies.

## Architecture Principles

### 1. Multi-Tenancy Design
- **Single Schema Multi-Tenant**: All companies share the same database schema
- **Data Isolation**: Every business model includes a `company` foreign key for complete isolation
- **User Access Control**: Users can belong to multiple companies via `CompanyUser` through table
- **Context Management**: Current company stored in user session

### 2. Accounting Framework
- **Double-Entry Bookkeeping**: All transactions maintain debit = credit balance
- **Historical Currency Rates**: Exchange rates are snapshotted on transactions
- **Hierarchical Chart of Accounts**: Support for nested account structures
- **Auto Journal Generation**: Invoices and receipts automatically create journal entries

### 3. Language and Localization
- **Arabic-Only Interface**: Complete RTL (Right-to-Left) support
- **Django Localization**: Using Django's i18n framework with Arabic language
- **Date/Time Handling**: Timezone-aware with configurable timezone per deployment

## Database Design

### Core Models

#### Company Model
```python
class Company(BaseModel):
    name = CharField(max_length=200)
    code = CharField(max_length=4, unique=True)
    currency_default = ForeignKey(Currency)
    # ... other fields
```

**Purpose**: Central tenant model for multi-company support
**Key Features**:
- Unique company code for invoice numbering
- Default currency for financial reporting
- Active status for temporary company disabling

#### Currency Model
```python
class Currency(BaseModel):
    code = CharField(max_length=3, unique=True)  # ISO 4217
    rate_to_base = DecimalField(max_digits=15, decimal_places=6)
    # ... other fields
```

**Currency Conversion Logic**:
- `value_in_base = amount × currency_rate`
- Rate represents: "amount of base currency per 1 unit of this currency"
- Rates are snapshotted on transactions for historical accuracy

#### Account Model
```python
class Account(BaseModel):
    company = ForeignKey(Company)
    code = CharField(max_length=20)  # Supports hierarchical codes like "1.1.01"
    parent = ForeignKey('self', null=True)
    account_type = CharField(choices=['asset', 'liability', 'equity', 'income', 'expense'])
    is_final = BooleanField()  # Only final accounts accept journal entries
    # ... balance tracking fields
```

**Account Hierarchy**:
- Root accounts (e.g., "1" for Assets) are containers
- Leaf accounts (is_final=True) accept transactions
- Account codes support flexible hierarchical numbering

### Transaction Models

#### Invoice Model
```python
class Invoice(BaseModel):
    company = ForeignKey(Company)
    invoice_type = CharField(choices=['sale', 'purchase', 'sale_return', 'purchase_return', 'opening_balance'])
    currency = ForeignKey(Currency)
    currency_rate = DecimalField()  # Snapshotted at creation
    payment_method = CharField(choices=['cash', 'credit'])
    # ... totals and status fields
```

**Invoice Types and Journal Mappings**:

1. **Cash Sale**:
   ```
   Dr. Cash Account          (amount)
   Cr. Sales Revenue         (amount)
   ```

2. **Credit Sale**:
   ```
   Dr. Accounts Receivable   (amount)
   Cr. Sales Revenue         (amount)
   ```

3. **Cash Purchase**:
   ```
   Dr. Purchase Expense      (amount)
   Cr. Cash Account          (amount)
   ```

4. **Credit Purchase**:
   ```
   Dr. Purchase Expense      (amount)
   Cr. Accounts Payable      (amount)
   ```

#### Receipt Model
```python
class Receipt(BaseModel):
    company = ForeignKey(Company)
    type = CharField(choices=['receipt', 'payment'])
    from_account = ForeignKey(Account)
    to_account = ForeignKey(Account)
    currency_rate = DecimalField()  # Snapshotted
    # ... other fields
```

**Receipt Journal Mappings**:

1. **Cash Receipt** (from customer):
   ```
   Dr. Cash Account          (amount)
   Cr. Accounts Receivable   (amount)
   ```

2. **Cash Payment** (to supplier):
   ```
   Dr. Accounts Payable      (amount)
   Cr. Cash Account          (amount)
   ```

#### Journal Entry Model
```python
class JournalEntry(BaseModel):
    company = ForeignKey(Company)
    currency = ForeignKey(Currency)
    currency_rate = DecimalField()  # Snapshotted
    source_model = CharField()      # 'invoice', 'receipt', 'manual'
    source_id = CharField()         # Reference to source document
    # ... validation and status fields
```

**Journal Entry Validation**:
- Must balance: `sum(debits) == sum(credits)`
- All lines must belong to final accounts
- Once posted, entries become immutable
- Base currency amounts calculated automatically

## Business Logic Services

### Invoice Processing Service
```python
class InvoiceJournalService:
    def create_journal_entry(self, invoice):
        # Determine account mappings based on invoice type
        # Create balanced journal entry
        # Handle currency conversion
        # Return created journal entry
```

### Receipt Processing Service  
```python
class ReceiptJournalService:
    def create_journal_entry(self, receipt):
        # Map receipt accounts to journal lines
        # Create balanced entry
        # Handle currency conversion
```

### Report Generation Service
```python
class ReportService:
    def generate_trial_balance(self, company, date_range):
        # Aggregate account balances
        # Apply date filters
        # Return structured report data
        
    def generate_balance_sheet(self, company, as_of_date):
        # Group accounts by type (Assets, Liabilities, Equity)
        # Calculate totals
        # Ensure balance (Assets = Liabilities + Equity)
```

## Authentication & Authorization

### Email OTP System
1. User enters email and password
2. System validates credentials
3. If user is inactive, OTP is generated and sent via email
4. User enters 6-digit OTP to activate account
5. Session is created with user authentication

### Multi-Company Access Control
```python
class CompanySelectionMiddleware:
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Check if user has selected a company
        # Redirect to company selection if needed
        # Auto-select if user has only one company
```

### Permission Model
- **Admin**: Full access to company data, can manage users
- **User**: Standard access to company data, cannot manage users
- **Superuser**: System-wide access, can access all companies

## Data Isolation Strategy

### Query Filtering
All model managers automatically filter by current company:
```python
# In views and services
current_company_id = request.session['current_company_id']
invoices = Invoice.objects.filter(company_id=current_company_id)
```

### Admin Interface Filtering
Django admin automatically filters querysets based on user's company access:
```python
def get_queryset(self, request):
    qs = super().get_queryset(request)
    if not request.user.is_superuser:
        user_companies = get_user_companies(request.user)
        qs = qs.filter(company_id__in=user_companies)
    return qs
```

## Audit Trail System

### AuditLog Model
```python
class AuditLog(BaseModel):
    model_name = CharField()
    object_id = CharField()
    action = CharField(choices=['create', 'update', 'delete'])
    performed_by = ForeignKey(User)
    changes = JSONField()  # Stores field-level changes
    company = ForeignKey(Company)
    ip_address = GenericIPAddressField()
```

### Audit Triggers
Implemented using Django signals:
```python
@receiver(post_save, sender=Invoice)
def log_invoice_changes(sender, instance, created, **kwargs):
    # Create audit log entry
    # Capture field changes for updates
    # Store in company context
```

## LLM Integration Architecture

### Analysis Service Interface
```python
class BaseLLMProvider:
    def analyze_report(self, report_data):
        # Abstract method for report analysis
        # Returns standardized analysis object
        
class HeuristicAnalyzer(BaseLLMProvider):
    def analyze_report(self, report_data):
        # Rule-based analysis for now
        # Placeholder for LLM integration
        
class OpenAIAnalyzer(BaseLLMProvider):
    def analyze_report(self, report_data):
        # OpenAI API integration
        # Send report data, get analysis back
```

### Analysis Response Format
```json
{
    "summary": ["نقطة ملخص 1", "نقطة ملخص 2"],
    "highlights": [
        "الإيرادات انخفضت بنسبة 10%",
        "ارتفاع في رصيد المورد س"
    ],
    "recommendations": []  // For future LLM integration
}
```

### Configuration
```python
# settings.py
DAFTAR_SETTINGS = {
    'ENABLE_LLM_ANALYSIS': False,
    'LLM_PROVIDER': 'heuristics',  # or 'openai', 'anthropic'
    'LLM_API_KEY': '',
}
```

## Performance Considerations

### Database Indexing
- Compound indexes on (company_id, date) for transaction tables
- Index on company_id for all business models
- Unique indexes on (company_id, code) for accounts
- Indexes on commonly filtered fields (status, type, etc.)

### Caching Strategy
- Session-based company context caching
- Query result caching for reports
- Template fragment caching for dashboard cards

### Pagination
- All list views implement pagination
- Large reports use chunked processing
- Excel export streams data for memory efficiency

## Security Measures

### Data Protection
- CSRF protection on all forms
- XSS prevention via Django template escaping
- SQL injection prevention via Django ORM
- Secure session handling

### Company Isolation
- All queries filtered by company context
- Admin interface respects company boundaries
- API endpoints (if added) validate company access

### Audit & Compliance
- Complete audit trail for financial transactions
- Immutable posted journal entries
- User action logging with IP addresses
- Backup and restore documentation

## Deployment Considerations

### Environment Configuration
```env
# Production settings
DEBUG=False
ALLOWED_HOSTS=yourdomain.com
SECRET_KEY=production-secret-key

# Database
DB_NAME=daftar_production
DB_USER=daftar_user
DB_PASSWORD=secure-password
DB_HOST=db-server
DB_PORT=3306

# Email
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.yourdomain.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
```

### Static Files & Media
- Static files served via web server (nginx/apache)
- Media files with proper access controls
- CDN integration for better performance

### Backup Strategy
- Daily database backups with retention policy
- Media files backup to cloud storage
- Point-in-time recovery capability

## Future Extensibility

### API Development
The system is designed to easily add REST API endpoints:
```python
# Future: Add Django REST Framework
# api/
#   serializers.py
#   viewsets.py
#   urls.py
```

### Mobile App Integration
- Authentication API ready
- Company selection API
- Report data API endpoints

### Advanced Analytics
- Data warehouse integration
- Business intelligence dashboards
- Machine learning for financial forecasting

### Multi-Language Support
Current Arabic-only design can be extended:
- Django i18n framework already in place
- Model fields can be localized
- UI components support RTL/LTR switching

## Testing Strategy

### Model Testing
```python
class InvoiceModelTest(TestCase):
    def test_journal_entry_creation(self):
        # Test auto journal generation
        # Verify debit/credit balance
        # Check currency conversion
```

### Service Testing
```python
class ReportServiceTest(TestCase):
    def test_trial_balance_accuracy(self):
        # Create test transactions
        # Generate trial balance
        # Verify mathematical accuracy
```

### Integration Testing
```python
class InvoiceWorkflowTest(TestCase):
    def test_complete_invoice_workflow(self):
        # Create invoice
        # Post journal entry
        # Verify account balances
        # Test report generation
```

This design ensures scalability, maintainability, and compliance with accounting standards while providing a robust foundation for future enhancements and integrations.
