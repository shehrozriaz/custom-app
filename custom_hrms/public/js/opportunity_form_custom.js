frappe.ui.form.on('Opportunity', {
    refresh(frm) {
        if (!frm.is_new()) {
            frm.add_custom_button(__('Bid Security'), function() {
                frappe.call({
                    method: "frappe.client.get_list",
                    args: {
                        doctype: "Bid Security",
                        filters: {
                            opportunity: frm.doc.name,
                            docstatus: 1
                        },
                        fields: ["name"],
                        limit: 1
                    },
                    callback: function(r) {
                        if (r.message && r.message.length > 0) {
                            frappe.set_route("Form", "Bid Security", r.message[0].name);
                        } else {
                            frappe.confirm(
                                __('Are you sure you want to Create Bid Security?'),
                                function() {
                                    frappe.new_doc("Bid Security", {
                                        customer: frm.doc.customer_name,
                                        opportunity: frm.doc.name,
                                        project: frm.doc.project,
                                        company: frm.doc.company,
                                        currency: frm.doc.currency,
                                    });
                                }
                            );
                        }
                    }
                });
            }, __('Create'));
        }
    }
});
