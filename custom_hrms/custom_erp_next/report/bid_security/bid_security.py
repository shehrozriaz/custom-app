# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
from datetime import date


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    """Define report columns based on updated DocType."""
    return [
        {"label": "Bid Security", "fieldname": "name", "fieldtype": "Link", "options": "Bid Security", "width": 180},
        {"label": "Opportunity", "fieldname": "opportunity", "fieldtype": "Link", "options": "Opportunity", "width": 150},
        {"label": "Customer", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
        {"label": "Project", "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
        {"label": "Declaration Date", "fieldname": "declaration_date", "fieldtype": "Date", "width": 120},
        {"label": "Declaration Reference No.", "fieldname": "declaration_reference_no", "fieldtype": "Data", "width": 150},
        {"label": "Currency", "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 100},
        {"label": "Amount", "fieldname": "amount", "fieldtype": "Int", "width": 120},
        {"label": "Type", "fieldname": "type", "fieldtype": "Data", "width": 100},
        {"label": "Bank", "fieldname": "bank", "fieldtype": "Link", "options": "Bank Account", "width": 120},
        {"label": "Issuing Date", "fieldname": "issuing_date", "fieldtype": "Date", "width": 120},
        {"label": "Expiry Date", "fieldname": "expiry_date", "fieldtype": "Date", "width": 120},
        {"label": "Security Reference Number", "fieldname": "security_reference_number", "fieldtype": "Data", "width": 150},
        {"label": "State", "fieldname": "state", "fieldtype": "Data", "width": 120},
    ]


def get_data(filters=None):
    """Fetch filtered data for the report based on updated DocType."""
    today = date.today()
    filters = filters or {}

    # Build dynamic filter dictionary based on provided filters
    bid_security_filters = {}
    if filters.get("customer"):
        bid_security_filters["customer"] = filters["customer"]
    if filters.get("project"):
        bid_security_filters["project"] = filters["project"]
    if filters.get("company"):
        bid_security_filters["company"] = filters["company"]
    if filters.get("opportunity"):
        bid_security_filters["opportunity"] = filters["opportunity"]
    if filters.get("currency"):
        bid_security_filters["currency"] = filters["currency"]
    if filters.get("declaration_reference_no"):
        bid_security_filters["declaration_reference_no"] = filters["declaration_reference_no"]
    if filters.get("security_reference_number"):
        bid_security_filters["security_reference_number"] = filters["security_reference_number"]

    bid_securities = frappe.get_all(
        "Bid Security",
        fields=[
            "name",
            "opportunity",
            "bid_declaration",
            "customer",
            "project",
            "declaration_date",
            "declaration_reference_no",
            "declaration_attachment",
            "currency",
            "company",
            "amount",
            "type",
            "bank",
            "issuing_date",
            "expiry_date",
            "security_reference_number",
            "bid_security_attachment",
            "state",
            "status",
            "declaration_to_security"
        ],
        filters=bid_security_filters,
        order_by="expiry_date asc"
    )

    data = []
    for bs in bid_securities:
        expiry_date = bs.get("expiry_date")
        status = "Expired" if expiry_date and expiry_date < today else "Active"
        data.append({
            "name": bs["name"],
            "opportunity": bs.get("opportunity"),
            "bid_declaration": "Yes" if bs.get("bid_declaration") else "No",
            "customer": bs.get("customer"),
            "project": bs.get("project"),
            "declaration_date": bs.get("declaration_date"),
            "declaration_reference_no": bs.get("declaration_reference_no"),
            "currency": bs.get("currency"),
            "company": bs.get("company"),
            "amount": bs.get("amount"),
            "type": bs.get("type"),
            "bank": bs.get("bank"),
            "issuing_date": bs.get("issuing_date"),
            "expiry_date": expiry_date,
            "state": bs.get("state"),
        })
    return data


def get_journal_entry(tender_name, remark):
    # This function is now obsolete for the new DocType/report structure
    return None, None
