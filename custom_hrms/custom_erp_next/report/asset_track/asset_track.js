// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.query_reports["Asset Track"] = {
	"filters": [
		{
			"fieldname": "asset",
			"label": "Asset",
			"fieldtype": "Link",
			"options": "Asset",
			"width": 180
		},
		{
			"fieldname": "asset_category",
			"label": "Asset Category",
			"fieldtype": "MultiSelectList",
			"width": 200,
			"default": ["Laptop"],
			get_data: function (txt) {
				return frappe.db.get_link_options("Asset Category", txt);
			}
		},
		{
			"fieldname": "employee",
			"label": "Employee",
			"fieldtype": "Link",
			"options": "Employee",
			"width": 180
		}
	],

	formatter: function (value, row, column, data, default_formatter) {
		if (column.fieldname === "asset_route" && data && data.asset_route) {
			return `
				<button class='btn btn-xs'
					onclick="openAssetRouteReport('${data.asset_route}')">
					View
				</button>
			`;
		}
		return default_formatter(value, row, column, data);
	}
};

window.openAssetRouteReport = function (asset_id) {
	frappe.set_route("query-report", "Asset Route History", {
		"asset": asset_id
	});

	setTimeout(() => {
		const page = frappe.pages[`query-report/Asset Route History`];
		if (page && page.page) {
			page.page.btn_primary.click();
		}
	}, 800);
};
