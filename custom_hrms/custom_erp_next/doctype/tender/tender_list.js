frappe.listview_settings['Tender'] = {
    add_fields: ["docstatus", "customer_name", "status"],

    get_indicator: function (doc) {
        if (doc.status) {
            if (doc.status === "Bid Submitted") {
                return [__("Bid Submitted"), "blue", "status,=,Bid Submitted"];
            } else if (doc.status === "Awarded") {
                return [__("Awarded"), "green", "status,=,Awarded"];
            } else if (doc.status === "Rejected") {
                return [__("Rejected"), "red", "status,=,Rejected"];
            } else if (doc.status === "Security Returned") {
                return [__("Security Returned"), "purple", "status,=,Security Returned"];
            } else if (doc.status === "Request Initiated For Security Bond") {
                return [__("Request Initiated For Security Bond"), "yellow", "status,=,Request Initiated For Security Bond"];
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
            ["Tender", "docstatus", "in", ["0", "1", "2"]]
        ]);
    }
};
