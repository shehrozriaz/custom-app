# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt


import frappe


def execute(filters=None):
	columns = [
		{"label": "Opportunity", "fieldname": "opportunity", "fieldtype": "Link", "options": "Opportunity", "width": 120},
		{"label": "Customer", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 120},
		{"label": "Project", "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 120},
		{"label": "Bid Security", "fieldname": "bid_security", "fieldtype": "Link", "options": "Bid Security", "width": 120},
		{"label": "Type", "fieldname": "type", "fieldtype": "Data", "width": 100},
		{"label": "Amount", "fieldname": "amount", "fieldtype": "Currency", "width": 100},
		{"label": "Issuing Date", "fieldname": "issuing_date", "fieldtype": "Date", "width": 100},
		{"label": "Expiry Date", "fieldname": "expiry_date", "fieldtype": "Date", "width": 100},
		{"label": "Reference Number", "fieldname": "security_reference_number", "fieldtype": "Data", "width": 120},
		{"label": "Deposit JE", "fieldname": "deposit_je", "fieldtype": "Link", "options": "Journal Entry", "width": 120},
		{"label": "Deposit JE Posting Date", "fieldname": "deposit_je_posting_date", "fieldtype": "Date", "width": 120},
		{"label": "Return JE", "fieldname": "return_je", "fieldtype": "Link", "options": "Journal Entry", "width": 120},
		{"label": "Return JE Posting Date", "fieldname": "return_je_posting_date", "fieldtype": "Date", "width": 120},
		{"label": "State", "fieldname": "state", "fieldtype": "Data", "width": 100},
	]

	data = []
	performance_securities = frappe.get_all(
		"Performance Security",
		fields=[
			"name",
			"opportunity",
			"customer",
			"project",
			"bid_security",
			"type",
			"amount",
			"issuing_date",
			"expiry_date",
			"security_reference_number",
			"state"
		],
		filters=filters or {}
	)

	for ps in performance_securities:
		row = {
			"opportunity": ps.get("opportunity"),
			"customer": ps.get("customer"),
			"project": ps.get("project"),
			"bid_security": ps.get("bid_security"),
			"type": ps.get("type"),
			"amount": ps.get("amount"),
			"issuing_date": ps.get("issuing_date"),
			"expiry_date": ps.get("expiry_date"),
			"security_reference_number": ps.get("security_reference_number"),
			"state": ps.get("state"),
			"deposit_je": None,
			"deposit_je_posting_date": None,
			"return_je": None,
			"return_je_posting_date": None,
		}

		def get_je_and_posting(ref_type, ref_name, remark_like):
			je_account = frappe.db.get_all(
				"Journal Entry Account",
				fields=["parent"],
				filters={
					"reference_type": ref_type,
					"reference_name": ref_name,
					"user_remark": ["like", remark_like],
					"docstatus": 1
				},
				limit=1
			)
			if not je_account:
				return None, None
			je_name = je_account[0]["parent"]
			je_posting_date = frappe.db.get_value("Journal Entry", je_name, "posting_date")
			return je_name, je_posting_date

		# Deposit Journal Entry
		deposit_je, deposit_je_posting = get_je_and_posting(
			"Performance Security", ps["name"], "%Performance Security deposit%"
		)
		row["deposit_je"] = deposit_je
		row["deposit_je_posting_date"] = deposit_je_posting

		# Return Journal Entry
		return_je, return_je_posting = get_je_and_posting(
			"Performance Security", ps["name"], "%Performance Security return%"
		)
		row["return_je"] = return_je
		row["return_je_posting_date"] = return_je_posting

		data.append(row)

	return columns, data