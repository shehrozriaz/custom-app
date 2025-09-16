# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe

def execute(filters=None):
	columns = [
		{"label": "Asset ID", "fieldname": "asset", "fieldtype": "Link", "options": "Asset", "width": 120},
		{"label": "Asset Name", "fieldname": "asset_name", "fieldtype": "Data", "width": 180},
		{"label": "From Date", "fieldname": "from_date", "fieldtype": "Date", "width": 120},
		{"label": "To Date", "fieldname": "to_date", "fieldtype": "Date", "width": 120},
		{"label": "Company", "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 140},
		{"label": "From Employee ID", "fieldname": "from_employee", "fieldtype": "Link", "options": "Employee", "width": 120},
		{"label": "From Employee Name", "fieldname": "from_employee_name", "fieldtype": "Data", "width": 180},
		{"label": "To Employee ID", "fieldname": "to_employee", "fieldtype": "Link", "options": "Employee", "width": 120},
		{"label": "To Employee Name", "fieldname": "to_employee_name", "fieldtype": "Data", "width": 180},
	]

	data = []
	asset = filters.get("asset") if filters else None
	if not asset:
		return columns, data

	movement_items = frappe.db.sql(
		"""
		SELECT
			asm.transaction_date,
			asm.name as movement_name,
			asm_item.asset,
			asm_item.asset_name,
			asm_item.company,
			asm_item.from_employee,
			asm_item.to_employee
		FROM `tabAsset Movement Item` asm_item
		JOIN `tabAsset Movement` asm ON asm.name = asm_item.parent
		WHERE asm_item.asset = %s AND asm.docstatus = 1
		ORDER BY asm.transaction_date ASC, asm.name ASC
		""",
		(asset,), as_dict=1
	)

	employee_ids = set()
	for row in movement_items:
		if row["from_employee"]:
			employee_ids.add(row["from_employee"])
		if row["to_employee"]:
			employee_ids.add(row["to_employee"])

	employee_names = {}
	if employee_ids:
		emp_tuples = frappe.db.sql(
			"""
			SELECT name, employee_name FROM `tabEmployee` WHERE name IN %s
			""",
			(tuple(employee_ids),), as_dict=1
		)
		for emp in emp_tuples:
			employee_names[emp["name"]] = emp["employee_name"]

	for idx, row in enumerate(movement_items):
		from_date = row["transaction_date"].date() if row["transaction_date"] else None
		to_date = movement_items[idx + 1]["transaction_date"].date() if idx + 1 < len(movement_items) and movement_items[idx + 1]["transaction_date"] else None
		from_employee = row["from_employee"]
		to_employee = row["to_employee"]
		data.append({
			"asset": row.get("asset", ""),
			"asset_name": row.get("asset_name", ""),
			"from_date": from_date,
			"to_date": to_date,
			"company": row.get("company", ""),
			"from_employee": from_employee,
			"from_employee_name": employee_names.get(from_employee, "") if from_employee else "",
			"to_employee": to_employee,
			"to_employee_name": employee_names.get(to_employee, "") if to_employee else "",
		})

	return columns, data
