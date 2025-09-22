// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.query_reports["Performance Security"] = {
	filters: [
		{
			fieldname: "opportunity",
			label: __("Opportunity"),
			fieldtype: "Link",
			options: "Opportunity",
			width: "120px",
		},
		{
			fieldname: "customer",
			label: __("Customer"),
			fieldtype: "Link",
			options: "Customer",
			width: "120px",
		},
		{
			fieldname: "project",
			label: __("Project"),
			fieldtype: "Link",
			options: "Project",
			width: "120px",
		},
		{
			fieldname: "bid_security",
			label: __("Bid Security"),
			fieldtype: "Link",
			options: "Bid Security",
			width: "120px",
		},
		{
			fieldname: "state",
			label: __("State"),
			fieldtype: "Select",
			options: "\nPerformance Security Submitted\nRequested Performance Security Return\nPerformance Security Returned",
			width: "120px",
		},
	],

	formatter: function(value, row, column, data, default_formatter) {
		return default_formatter(value, row, column, data);
	},
};
