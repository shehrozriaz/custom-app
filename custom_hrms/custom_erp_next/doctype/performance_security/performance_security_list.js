// // Copyright (c) 2025, Inara and contributors
// // For license information, please see license.txt


frappe.listview_settings['Performance Security'] = {
    add_fields: ["docstatus", "customer", "state"],

    get_indicator: function (doc) {
        if (doc.state) {
            if (doc.state === "Performance Security Submitted") {
            return [__("Performance Security Submitted"), "blue", "state,=,Performance Security Submitted"];
            } else if (doc.state === "Requested Performance Security Return") {
            return [__("Requested Performance Security Return"), "orange", "state,=,Requested Performance Security Return"];
            } else if (doc.state === "Performance Security Returned") {
            return [__("Performance Security Returned"), "green", "state,=,Performance Security Returned"];
            }
        }
        
        if (doc.docstatus === 1) {
            return [__("Submitted"), "green", "docstatus,=,1"];
        } else if (doc.docstatus === 2) {
            return [__("Cancelled"), "red", "docstatus,=,2"];
        } else {
            return [__("Draft"), "orange", "docstatus,=,0"];
        }
    },

    onload: function (listview) {
        listview.filter_area.clear();

        listview.filter_area.add([
            ["Performance Security", "docstatus", "in", ["0", "1", "2"]]
        ]);
    }
};
