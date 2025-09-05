# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

from frappe import _

def get_data():
	"""Dashboard configuration for Performance Bond"""
	return {
		"fieldname": "performance_bond",
		"non_standard_fieldnames": {
			"Journal Entry": "reference_name",
			"Tender": "name"
		},
		"transactions": [
			{
				"label": _("Related Documents"),
				"items": [
					"Tender",
				]
			},
			{
				"label": _("Accounting"),
				"items": [
					"Journal Entry"
				]
			}
		]
	}
