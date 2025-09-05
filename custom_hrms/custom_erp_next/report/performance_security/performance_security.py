# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt


import frappe


def execute(filters=None):
	columns = [
		{"label": "From Opportunity", "fieldname": "from_opportunity", "fieldtype": "Link", "options": "Opportunity", "width": 120},
		{"label": "Customer Name", "fieldname": "customer_name", "fieldtype": "Link", "options": "Customer", "width": 120},
		{"label": "Project", "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 120},
		{"label": "From Bid Security", "fieldname": "from_bid_security", "fieldtype": "Link", "options": "Tender", "width": 120},
		{"label": "Converted To Performance", "fieldname": "converted_to_performance", "fieldtype": "Check", "width": 80},
		{"label": "Type", "fieldname": "type", "fieldtype": "Data", "width": 100},
		{"label": "Amount", "fieldname": "amount", "fieldtype": "Currency", "width": 100},
		{"label": "Issuing Date", "fieldname": "issuing_date", "fieldtype": "Date", "width": 100},
		{"label": "Expiry Date", "fieldname": "expiry_date", "fieldtype": "Date", "width": 100},
		{"label": "Reference Number", "fieldname": "reference_number", "fieldtype": "Data", "width": 120},
		{"label": "Deposit JE", "fieldname": "deposit_je", "fieldtype": "Link", "options": "Journal Entry", "width": 120},
		{"label": "Deposit JE Posting Date", "fieldname": "deposit_je_posting_date", "fieldtype": "Date", "width": 120},
		{"label": "Return JE", "fieldname": "return_je", "fieldtype": "Link", "options": "Journal Entry", "width": 120},
		{"label": "Return JE Posting Date", "fieldname": "return_je_posting_date", "fieldtype": "Date", "width": 120},
	]

	data = []
	# Fetch all Performance Bond records with required fields
	perf_bonds = frappe.get_all(
		"Performance Bond",
		fields=[
			"name",
			"from_opportunity",
			"customer_name",
			"project",
			"from_bid_security",
			"type",
			"amount",
			"issuing_date",
			"expiry_date",
			"reference_number"
		]
	)

	for pb in perf_bonds:
		row = {
			"from_opportunity": pb.get("from_opportunity"),
			"customer_name": pb.get("customer_name"),
			"project": pb.get("project"),
			"from_bid_security": pb.get("from_bid_security"),
			"type": None,
			"amount": None,
			"issuing_date": None,
			"expiry_date": None,
			"reference_number": None,
			"converted_to_performance": 0,
			"deposit_je": None,
			"deposit_je_posting_date": None,
			"return_je": None,
			"return_je_posting_date": None,
		}

		tender = None
		if pb.get("from_bid_security"):
			tender = frappe.db.get_value(
				"Tender",
				pb["from_bid_security"],
				["converted_to_performance", "type", "amount", "issuing_date", "expiry_date", "reference_number"],
				as_dict=True
			)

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

		if tender and tender.get("converted_to_performance"):
			# If converted, get from Tender
			row["converted_to_performance"] = 1
			row["type"] = tender.get("type")
			row["amount"] = tender.get("amount")
			row["issuing_date"] = tender.get("issuing_date")
			row["expiry_date"] = tender.get("expiry_date")
			row["reference_number"] = tender.get("reference_number")
			return_je, return_je_posting = get_je_and_posting(
				"Tender", pb["from_bid_security"], f"%Performance Bond return%"
			)
			if not return_je:
				return_je, return_je_posting = get_je_and_posting(
					"Performance Bond", pb["name"], f"%Performance Bond return%"
				)
			row["return_je"] = return_je
			row["return_je_posting_date"] = return_je_posting
			row["deposit_je"] = "No"
			row["deposit_je_posting_date"] = "No"
		else:
			# Not converted, get from Performance Bond
			row["type"] = pb.get("type")
			row["amount"] = pb.get("amount")
			row["issuing_date"] = pb.get("issuing_date")
			row["expiry_date"] = pb.get("expiry_date")
			row["reference_number"] = pb.get("reference_number")

			deposit_je, deposit_je_posting = get_je_and_posting(
				"Performance Bond", pb["name"], f"%Performance Bond deposit%"
			)
			return_je, return_je_posting = get_je_and_posting(
				"Performance Bond", pb["name"], f"%Performance Bond return%"
			)
			row["deposit_je"] = deposit_je
			row["deposit_je_posting_date"] = deposit_je_posting
			row["return_je"] = return_je
			row["return_je_posting_date"] = return_je_posting

		data.append(row)

	return columns, data