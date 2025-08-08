// Copyright (c) 2016, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.query_reports["Employee Salary Report"] = {
filters: [
	{
		fieldname: "payroll_period",
		label: __("Payroll Period"),
		fieldtype: "Link",
		options: "Payroll Period",
		reqd: 1,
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
		fieldname: "employee",
		label: __("Employee"),
		fieldtype: "Link",
		options: "Employee",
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
		fieldname: "department",
		label: __("Department"),
		fieldtype: "Link",
		options: "Department",
		width: "100px",
		get_query: function () {
			return {
				filters: {
					company: frappe.query_report.get_filter_value("company"),
				},
			};
		},
	},
	{
		fieldname: "designation",
		label: __("Designation"),
		fieldtype: "Link",
		options: "Designation",
		width: "100px",
	},
	{
		fieldname: "branch",
		label: __("Branch"),
		fieldtype: "Link",
		options: "Branch",
		width: "100px",
	},
],

formatter: function(value, row, column, data, default_formatter) {
	return default_formatter(value, row, column, data);
},
};
