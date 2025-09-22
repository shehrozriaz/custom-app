frappe.listview_settings['Bid Security'] = {
    add_fields: ["docstatus", "customer", "state"],

    get_indicator: function (doc) {
        if (doc.state) {
            if (doc.state === "Bid Submitted") {
                return [__("Bid Submitted"), "blue", "state,=,Bid Submitted"];
            } else if (doc.state === "Awarded") {
                return [__("Awarded"), "green", "state,=,Awarded"];
            } else if (doc.state === "Rejected") {
                return [__("Rejected"), "red", "state,=,Rejected"];
            } else if (doc.state === "Bid Entry Recorded") {
                return [__("Bid Entry Recorded"), "cyan", "state,=,Bid Entry Recorded"];
            } else if (doc.state === "Bid Return Entry Recorded") {
                return [__("Bid Return Entry Recorded"), "green", "state,=,Bid Return Entry Recorded"];
            } else if (doc.state === "Security Returned") {
                return [__("Security Returned"), "purple", "state,=,Security Returned"];
            } else if (doc.state === "Converted to Performance Bond") {
                return [__("Converted to Performance Bond"), "yellow", "state,=,Converted to Performance Bond"];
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
            ["Bid Security", "docstatus", "in", ["0", "1", "2"]]
        ]);
    }
};
