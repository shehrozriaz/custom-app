# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
from datetime import date


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    """Define report columns."""
    return [
        {"label": "From Opportunity", "fieldname": "name", "fieldtype": "Data", "width": 180},
        {"label": "Customer Name", "fieldname": "customer_name", "fieldtype": "Data", "width": 180},
        {"label": "Project", "fieldname": "project", "fieldtype": "Data", "width": 150},
        {"label": "Bid Declaration Date", "fieldname": "declaration_posting_date", "fieldtype": "Date", "width": 140},
        {"label": "Reference Number", "fieldname": "reference_number", "fieldtype": "Data", "width": 160},
        {"label": "Issuing Date", "fieldname": "issuing_date", "fieldtype": "Date", "width": 120},
        {"label": "Expiry Date", "fieldname": "expiry_date", "fieldtype": "Date", "width": 120},
        {"label": "Declaration", "fieldname": "is_bid_security_declaration", "fieldtype": "Data", "width": 120},
        {"label": "Type", "fieldname": "type", "fieldtype": "Data", "width": 100},
        {"label": "Amount", "fieldname": "amount", "fieldtype": "Currency", "width": 120},
        {"label": "Bid Posting Date", "fieldname": "bid_security_posting_date", "fieldtype": "Date", "width": 140},
        {"label": "Bid Security", "fieldname": "bid_security_journal_entry", "fieldtype": "Link", "options": "Journal Entry", "width": 150},
        {"label": "Bid Return Posting Date", "fieldname": "bid_security_return_posting_date", "fieldtype": "Date", "width": 150},
        {"label": "Bid Return", "fieldname": "bid_security_return_journal_entry", "fieldtype": "Link", "options": "Journal Entry", "width": 150},
        {"label": "Expired", "fieldname": "status", "fieldtype": "Data", "width": 100},
        {"label": "Project Status", "fieldname": "project_status", "fieldtype": "Data", "width": 140},
        {"label": "Converted to Performance Bond", "fieldname": "converted_to_performance", "fieldtype": "Data", "width": 180},
        
    ]


def get_data(filters=None):
    """Fetch filtered data for the report."""
    today = date.today()
    filters = filters or {}

    # Build dynamic filter dictionary based on provided filters
    tender_filters = {}

    if filters.get("customer_name"):
        tender_filters["customer_name"] = filters["customer_name"]

    if filters.get("project"):
        tender_filters["project"] = filters["project"]

    if filters.get("company"):
        tender_filters["company"] = filters["company"]

    if filters.get("from_opportunity"):
        tender_filters["from_opportunity"] = filters["from_opportunity"]

    if filters.get("currency"):
        tender_filters["currency"] = filters["currency"]
    
    if filters.get("reference_number"):
        tender_filters["reference_number"] = filters["reference_number"]

    # Fetch tenders based on filters
    tenders = frappe.get_all(
        "Tender",
        fields=[
            "name",
            "customer_name",
            "project",
            "issuing_date",
            "expiry_date",
            "type",
            "amount",
            "is_bid_security_declaration",
            "declaration_posting_date",
            "project_status",
            "converted_to_performance",
            "reference_number"
        ],
        filters=tender_filters,
        order_by="expiry_date asc"
    )

    data = []
    for tender in tenders:
        expiry_date = tender.get("expiry_date")
        status = "Expired" if expiry_date and expiry_date < today else "Active"

        # Fetch bid security journal entry
        bid_security_je_name, bid_security_je_posting_date = get_journal_entry(
            tender["name"], f"%Bid Bond deposit for Tender {tender['name']}%"
        )

        # Fetch bid security return journal entry
        bid_security_return_name, bid_security_return_posting_date = get_journal_entry(
            tender["name"], f"%Security refund for Tender {tender['name']}%"
        )

        data.append({
            "name": tender["name"],
            "customer_name": tender.get("customer_name"),
            "project": tender.get("project"),
            "reference_number": tender.get("reference_number"),
            "issuing_date": tender.get("issuing_date"),
            "declaration_posting_date": tender.get("declaration_posting_date"),
            "expiry_date": expiry_date,
            "is_bid_security_declaration": "Yes" if tender.get("is_bid_security_declaration") else "No",
            "type": tender.get("type"),
            "amount": tender.get("amount") if bid_security_je_name else None,
            "bid_security_journal_entry": bid_security_je_name,
            "bid_security_posting_date": bid_security_je_posting_date,
            "bid_security_return_journal_entry": (
                "No" if tender.get("converted_to_performance") else bid_security_return_name
            ),
            "bid_security_return_posting_date": bid_security_return_posting_date,
            "status": "Yes" if status == "Expired" else "No",
            "project_status": tender.get("project_status"),
            "converted_to_performance": "Yes" if tender.get("converted_to_performance") else "No",
        })

    return data


def get_journal_entry(tender_name, remark):
    """Fetch the journal entry name and posting date."""
    journal_entry = frappe.db.get_all(
        "Journal Entry Account",
        fields=["parent"],
        filters={
            "reference_type": "Tender",
            "reference_name": tender_name,
            "user_remark": ["like", remark],
            "docstatus": 1
        },
        limit=1
    )

    if not journal_entry:
        return None, None

    je_name = journal_entry[0]["parent"]
    je_posting_date = frappe.db.get_value("Journal Entry", je_name, "posting_date")
    return je_name, je_posting_date
