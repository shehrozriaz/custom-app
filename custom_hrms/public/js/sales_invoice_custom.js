frappe.ui.form.on("Sales Invoice", {
    refresh(frm) {
        if (frm.doc.docstatus === 1 && frm.doc.status === "Paid") {
            frm.add_custom_button(__('Test Button'), function() {
                frappe.msgprint("Custom button clicked!");
            }, __("Create"));
        }
    }
});
