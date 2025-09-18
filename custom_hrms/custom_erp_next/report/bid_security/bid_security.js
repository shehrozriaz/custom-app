// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.query_reports["Bid Security"] = {
	
filters: [
	{
		fieldname: "from_opportunity",
		label: __("From Opportunity"),
		fieldtype: "Link",
		options: "Opportunity",
		width: "120px",
	},
	{
		fieldname: "currency",
		fieldtype: "Link",
		options: "Currency",
		label: __("Currency"),
		default: erpnext.get_currency(frappe.defaults.get_default("Company")),
		width: "50px",
	},
	{
		fieldname: "customer_name",
		label: __("Customer"),
		fieldtype: "Link",
		options: "Customer",
		width: "100px",
	},
	{
		fieldname: "company",
		label: __("Company"),
		fieldtype: "Link",
		options: "Company",
		default: frappe.defaults.get_user_default("Company"),
		width: "100px",
		reqd: 1,
	},
	{
		fieldname: "project",
		label: __("Project"),
		fieldtype: "Link",
		options: "Project",
		width: "100px",
	},
	{
		fieldname: "reference_number",
		label: __("Reference Number"),
		fieldtype: "Data",
		width: "120px",
	},
],

formatter: function(value, row, column, data, default_formatter) {
	return default_formatter(value, row, column, data);
},
};
