# Security and Development Guidelines for Dafter (دفتر)

## Authentication and Authorization
- Use Django's built-in authentication system
- Email OTP for signup/login verification (no SMS)
- Two roles only: Admin (superuser) and User (normal user)
- No complex RBAC beyond Admin/User distinction
- Session-based authentication (no JWT/API tokens)

## Security Practices
- Use Django's CSRF protection on all forms
- XSS prevention via Django template escaping
- SQL injection prevention via Django ORM
- Secure password hashing (Django default)
- Proper session management
- Input validation on all forms

## Audit and Privacy
- Comprehensive audit logging for all financial models
- AuditLog model captures: model_name, object_id, action, user, timestamp, changes
- Users cannot delete their own audit entries
- Sensitive data protection in logs
- Proper data isolation between companies

## Development Standards
- Use Django best practices for app separation
- Clean, modular code with inline English comments
- Document all accounting logic and currency conversions
- Type hints where appropriate
- Proper error handling and user messaging
- Settings management for different environments

## Email Configuration
- Configurable SMTP settings via Django settings
- Email OTP with expiration
- Professional email templates
- Proper error handling for email failures
- Development email backend for testing

## Data Protection
- Ensure company data isolation at database level
- No data leakage between companies
- Proper backup/restore documentation
- Sensitive configuration via environment variables
- Database connection security (SSL recommended)
