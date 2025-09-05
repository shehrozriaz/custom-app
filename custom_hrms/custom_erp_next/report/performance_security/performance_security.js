// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.query_reports["Performance Security"] = {
	
filters: [
	{
		fieldname: "from_opportunity",
		label: __("From Opportunity"),
		fieldtype: "Link",
		options: "Opportunity",
		width: "120px",
	},
],

formatter: function(value, row, column, data, default_formatter) {
	return default_formatter(value, row, column, data);
},
};
