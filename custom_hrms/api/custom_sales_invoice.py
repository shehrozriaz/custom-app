import frappe

@frappe.whitelist()
def get_str_entry(sales_invoice: str = None):
   
    if not sales_invoice:
        return {"status": "error", "message": "No Sales Invoice provided"}

    refs = frappe.get_all(
        "Payment Entry Reference",
        filters={"reference_doctype": "Sales Invoice", "reference_name": sales_invoice},
        fields=["parent"]
    )

    if not refs:
        return {"status": "empty", "message": "No Payment Entries found", "entries": []}

    payment_entry_names = [d.parent for d in refs]

    deductions = frappe.get_all(
        "Payment Entry Deduction",
        filters={
            "parent": ["in", payment_entry_names],
            "account": "Sales Tax Receivable - IT"
        },
        fields=["name", "parent", "account", "amount", "cost_center", "custom_st_received"]
    )

    if not deductions:
        return {
            "status": "empty",
            "message": "No Sales Tax Receivable deductions found",
            "entries": []
        }

    return {
        "status": "success",
        "message": f"Found {len(deductions)} deduction(s)",
        "entries": [
            {
                "deduction_name": d.name,
                "payment_entry": d.parent,
                "account": d.account,
                "amount": d.amount,
                "cost_center": d.cost_center,
                "st_received": bool(d.custom_st_received)
            }
            for d in deductions
        ]
    }

def get_bank_account(bank_name: str) -> str:
    """Get bank account for the selected issuing bank"""
    bank_accounts = frappe.get_all(
        "Bank Account",
        fields=["account"],
        filters={
            "is_company_account": 1,
            "name": bank_name
        }
    )
    return bank_accounts[0]["account"] if bank_accounts else bank_name



@frappe.whitelist()
def submit_st_received(sales_invoice, entries, posting_date, reference_no, reference_date, company_bank_account, party, company):
    import json
    try:
        with frappe.db.transaction():
            bank_account = get_bank_account(company_bank_account)

            if isinstance(entries, str):
                entries = json.loads(entries)
            if isinstance(entries, list):
                entries = [json.loads(e) if isinstance(e, str) else e for e in entries]

            je = frappe.get_doc({
                "doctype": "Journal Entry",
                "voucher_type": "Bank Entry",
                "posting_date": posting_date,
                "cheque_no": reference_no,
                "cheque_date": reference_date,
                "company": company,
                "accounts": []
            })

            for entry in entries:
                je.append("accounts", {
                    "account": entry["account"],
                    "debit_in_account_currency": entry["amount"],
                    "cost_center": entry.get("cost_center"),
                    "party_type": "Customer",
                    "party": party,
                })
                frappe.db.set_value(
                    "Payment Entry Deduction",
                    entry["deduction_name"],
                    "custom_st_received",
                    1
                )

            total_amount = sum(e["amount"] for e in entries)
            je.append("accounts", {
                "account": bank_account,
                "credit_in_account_currency": total_amount,
            })

            je.insert()
            je.submit()

            return {
                "status": "success",
                "message": f"Journal Entry {je.name} submitted",
                "journal_entry": je.name
            }
    except Exception as e:
        frappe.log_error(message=str(e), title="submit_st_received Error")
        return {
            "status": "error",
            "message": f"An error occurred: {str(e)}"
        }