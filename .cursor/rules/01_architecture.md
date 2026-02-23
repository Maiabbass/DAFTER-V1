# Architecture Guidelines for Dafter (دفتر) Platform

## Core Technology Stack
- **Framework**: Django MVT (Model-View-Template) - NO REST API
- **Database**: MySQL (no Docker/Kubernetes)
- **Templates**: Django Templates with RTL Arabic support
- **Authentication**: Django auth system with email OTP (no SMS)
- **Multi-tenancy**: Single-schema multi-tenant with Company FK isolation

## App Structure Requirements
- **core**: Company, UserProfile, base models
- **accounts**: Account model and chart of accounts
- **catalog**: Material/Item management
- **invoices**: Invoice and InvoiceLine models
- **receipts**: Receipt/Payment models
- **journal**: JournalEntry and JournalEntryLine models
- **reports**: Financial reporting functionality
- **analysis**: Report analysis service (LLM-ready placeholder)

## Database Design Principles
- All business models MUST have `company = ForeignKey(Company)` for isolation
- Use Decimal fields for all monetary values (never FloatField)
- Snapshot currency rates on transactions (never rely on dynamic rates)
- Implement proper audit trails for all financial transactions
- Maintain referential integrity with appropriate constraints

## Multi-Company Isolation Rules
- Every query MUST be filtered by current company context
- Users can belong to multiple companies via CompanyUser through table
- Company selection required at login (auto-select if only one company)
- All views/forms must respect company isolation
- Admin interface must show company context clearly
