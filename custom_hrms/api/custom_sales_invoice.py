import frappe

@frappe.whitelist()
def get_str_entry(sales_invoice: str = None):
   
    if not sales_invoice:
        return {"status": "error", "message": "No Sales Invoice provided"}

    # --- Step 1: Find Payment Entries referencing this Sales Invoice ---
    refs = frappe.get_all(
        "Payment Entry Reference",
        filters={"reference_doctype": "Sales Invoice", "reference_name": sales_invoice},
        fields=["parent"]
    )

    if not refs:
        return {"status": "empty", "message": "No Payment Entries found", "entries": []}

    payment_entry_names = [d.parent for d in refs]

    # --- Step 2: Get deductions for 'Sales Tax Receivable - IT' ---
    deductions = frappe.get_all(
        "Payment Entry Deduction",
        filters={
            "parent": ["in", payment_entry_names],
            "account": "Sales Tax Receivable - IT"
        },
        fields=["parent", "account", "amount", "cost_center", "custom_st_received"]
    )

    if not deductions:
        return {
            "status": "empty",
            "message": "No Sales Tax Receivable deductions found",
            "entries": []
        }

    # --- Step 3: Return structured data including Account ---
    return {
        "status": "success",
        "message": f"Found {len(deductions)} deduction(s)",
        "entries": [
            {
                "payment_entry": d.parent,
                "account": d.account,
                "amount": d.amount,
                "cost_center": d.cost_center,
                "st_received": bool(d.custom_st_received)
            }
            for d in deductions
        ]
    }


@frappe.whitelist()
def submit_st_received(sales_invoice, entries, posting_date, reference_no, reference_date, company_bank_account, party, company):
    print("submit_st_received called")
    print("Received Arguments:")
    print(f"sales_invoice: {sales_invoice}")
    print(f"entries: {entries}")
    print(f"posting_date: {posting_date}")
    print(f"reference_no: {reference_no}")
    print(f"reference_date: {reference_date}")
    print(f"company_bank_account: {company_bank_account}")
    print(f"party: {party}")
    print(f"company: {company}")