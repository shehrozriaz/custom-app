# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe

def execute(filters=None):
    """
    Entry point for the report. Returns columns and filtered data.
    """
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_columns():
    """
    Returns the list of columns for the report.
    """
    return [
        {"label": "Asset", "fieldname": "asset", "fieldtype": "Link", "options": "Asset", "width": 150},
        {"label": "Asset Name", "fieldname": "asset_name", "fieldtype": "Data", "width": 150},
        {"label": "Asset Category", "fieldname": "asset_category", "fieldtype": "Link", "options": "Asset Category", "width": 120},
        {"label": "Item Description", "fieldname": "item_description", "fieldtype": "Data", "width": 200},
        {"label": "Custodian", "fieldname": "current_custodian", "fieldtype": "Link", "options": "Employee", "width": 120},
        {"label": "Custodian Name", "fieldname": "custodian_name", "fieldtype": "Data", "width": 150},
        {"label": "Department", "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 120},
        {"label": "Asset Route", "fieldname": "asset_route", "fieldtype": "Data", "width": 100},
    ]

def get_data(filters=None):
    """
    Fetches asset data with applied filters and enriches with item and custodian names.
    """
    """
    Fetches asset data with applied filters and enriches with item and custodian names.
    """
    asset_filters = {"docstatus": ["<", 2]}

    if filters:
        if filters.get("asset"):
            asset_filters["name"] = filters["asset"]

        if filters.get("asset_category"):
            cat_val = filters["asset_category"]
            if isinstance(cat_val, str):
                import json
                try:
                    cat_val = json.loads(cat_val)
                except Exception:
                    cat_val = [cat_val]
            if isinstance(cat_val, list) and cat_val:
                asset_filters["asset_category"] = ["in", cat_val]

        if filters.get("employee"):
            asset_filters["custodian"] = filters["employee"]

    asset_filters["docstatus"] = 1
    assets = frappe.db.get_all(
        "Asset",
        fields=[
            "name as asset",
            "asset_name",
            "asset_category",
            "item_code",
            "custodian as current_custodian"
        ],
        filters=asset_filters
    )

    item_codes = [a["item_code"] for a in assets if a.get("item_code")]
    custodian_ids = [a["current_custodian"] for a in assets if a.get("current_custodian")]

    item_descriptions = {}
    if item_codes:
        for d in frappe.db.get_all("Item", fields=["name", "description"], filters={"name": ["in", item_codes]}):
            item_descriptions[d["name"]] = d["description"]

    custodian_info = {}
    if custodian_ids:
        for d in frappe.db.get_all("Employee", fields=["name", "employee_name", "department"], filters={"name": ["in", custodian_ids]}):
            custodian_info[d["name"]] = {"employee_name": d["employee_name"], "department": d.get("department", "")}

    for asset in assets:
        code = asset.get("item_code")
        asset["item_description"] = item_descriptions.get(code, "") if code else ""
        asset.pop("item_code", None)

        custodian_id = asset.get("current_custodian")
        if custodian_id and custodian_id in custodian_info:
            asset["custodian_name"] = custodian_info[custodian_id]["employee_name"]
            asset["department"] = custodian_info[custodian_id]["department"]
        else:
            asset["custodian_name"] = ""
            asset["department"] = ""

        # Add asset_route field for button rendering
        asset["asset_route"] = asset["asset"] if asset.get("asset") else ""

    return assets