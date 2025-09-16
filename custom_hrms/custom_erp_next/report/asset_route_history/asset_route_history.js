// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.query_reports["Asset Route History"] = {
	"filters": [
		{
			fieldname: "asset",
			label: __("Asset"),
			fieldtype: "Link",
			options: "Asset",
			reqd: 0
		}
	]
};
