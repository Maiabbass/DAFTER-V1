# Accounting Business Rules for Dafter (دفتر) Platform

## Currency Management
- Each company has ONE base currency (Company.currency_default)
- All reporting must be available in base currency
- Currency conversion formula: `value_in_base = amount × currency_rate`
- Rate interpretation: "amount of base currency per 1 unit of invoice currency"
- ALWAYS snapshot currency_rate on transactions (Invoice/Receipt/JournalEntry)
- Never rely on dynamic rates for historical records

## Auto Journal Entry Generation
### Cash Sale (Sale + Cash):
```
Debit: CashAccount (amount)
Credit: SalesRevenue (amount)
Narration: "Sale Invoice #XXX"
```

### Credit Sale (Sale + Credit):
```
Debit: AccountsReceivable (customer account)
Credit: SalesRevenue (amount)
Narration: "Credit Sale Invoice #XXX"
```

### Cash Purchase (Purchase + Cash):
```
Debit: PurchaseExpense (amount)
Credit: CashAccount (amount)
Narration: "Purchase Invoice #XXX"
```

### Receipt (Payment from Customer):
```
Debit: CashAccount (amount)
Credit: AccountsReceivable (customer account)
Narration: "Receipt #XXX from [Customer]"
```

## Validation Rules
- Journal entries MUST balance: sum(debits) == sum(credits)
- Use Decimal with minimum 2 decimal places for all monetary values
- Invoice numbers: auto-increment per company and per type
- Journal numbers: global per company sequence
- All financial transactions require audit logging

## Account Structure
- Hierarchical chart of accounts with parent/child relationships
- Account codes support hierarchical structure (e.g., 1.1.01)
- Account types: Asset, Liability, Equity, Income, Expense
- is_final flag indicates leaf accounts (can have transactions)
- Only final accounts can have journal entries posted to them
