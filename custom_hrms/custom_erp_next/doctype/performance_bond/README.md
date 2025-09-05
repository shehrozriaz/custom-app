# Performance Bond DocType

## Overview

The Performance Bond DocType is designed to manage performance bonds in the context of tender and project management. It handles the creation, submission, and return processes for performance bonds with proper accounting integration.

## Features

### Status Management
- **Performance Bond Initiated**: Initial status after document submission
- **Performance Bond Submitted**: After creating the journal entry for bond deposit
- **Requested Security Bond Return**: When security bond return is requested
- **Security Bond Returned**: After processing security bond return
- **Requested Performance Bond Return**: When performance bond return is requested
- **Performance Bond Returned**: After processing performance bond return

### Key Functionality

#### 1. Performance Bond Creation
- Creates journal entries for performance bond deposits
- Validates required fields (amount, company, account, issuing bank)
- Updates related tender documents

#### 2. Security Bond Return
- Handles the return of bid security bonds
- Creates reversal journal entries
- Updates document status appropriately

#### 3. Performance Bond Return
- Processes performance bond returns
- Creates appropriate accounting entries
- Maintains audit trail

### Validation Rules

#### Document Level
- Required fields: from_opportunity, from_bid_security, company, currency
- Amount must be greater than zero
- Validity date cannot be in the past
- Customer name and type required for submission

#### Account Validation
- Ensures account belongs to the selected company
- Validates bank account mapping for issuing banks

### Integration Points

#### Tender Integration
- Links to Tender documents via `from_bid_security` field
- Updates performance bond flags in tender documents
- Fetches tender details automatically

#### Journal Entry Integration
- Creates journal entries for bond deposits and returns
- Maintains proper reference linking
- Handles debit/credit accounting correctly

### Security Features

- Proper error handling with logging
- Validation at multiple levels
- Audit trail maintenance
- Permission-based access control

## Usage Workflow

1. **Create Performance Bond**: Link to tender and opportunity
2. **Submit Document**: Initial validation and status update
3. **Create Performance Bond Entry**: Generate journal entry for deposit
4. **Request Security Return** (if applicable): For bonds with bid security
5. **Record Security Return**: Process the security bond return
6. **Request Performance Bond Return**: When project is complete
7. **Record Performance Bond Return**: Final return processing

## Code Structure

### Python Files
- `performance_bond.py`: Main document class with business logic
- `test_performance_bond.py`: Unit tests
- `performance_bond_dashboard.py`: Dashboard configuration

### JavaScript Files
- `performance_bond.js`: Form scripts and custom buttons
- `performance_bond_list.js`: List view customizations

### Configuration
- `performance_bond.json`: DocType definition and field structure

## Best Practices

1. Always validate data before processing
2. Use status constants for consistency
3. Log errors appropriately
4. Maintain proper error handling
5. Follow the established pattern from Tender DocType

## Error Handling

The system includes comprehensive error handling:
- Field validation errors
- Account/company mismatch errors
- Bank account resolution errors
- Journal entry creation errors
- Status update errors

All errors are logged to Frappe's error log system for debugging and audit purposes.
