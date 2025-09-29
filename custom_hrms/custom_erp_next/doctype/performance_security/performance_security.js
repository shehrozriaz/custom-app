// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.ui.form.on("Performance Security", {
	refresh(frm) {

        if (frm.doc.docstatus === 1 && !frm.doc.state && !frm.doc.bid_security) {
            const allowed_roles = ["Accounts Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
            if (user_has_access) {
                frm.add_custom_button(__('Submit Entry'), function() {
                    call_method(frm, "create_security_entry", {}, 
                    __("Bid Security Entry created successfully!"));
                }).addClass("btn-secondary");
            }
        }

        if (frm.doc.docstatus === 1 && !frm.doc.state && frm.doc.bid_security) {
            const allowed_roles = ["Sales Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
            if (user_has_access) {
                frm.add_custom_button(__('Security Returned'), function() {
                    confirm_and_update_status(frm, "Security Returned", __("Are you sure you want to request Finance Team to record return of the security?"), __("Security Returned successfully!"));
                });
            }

        }


        if (frm.doc.docstatus === 1 && frm.doc.state === "Performance Security Submitted") {
             const allowed_roles = ["Sales Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
            if (user_has_access) {
                frm.add_custom_button(__('Security Returned'), function() {
                    confirm_and_update_status(frm, "Security Returned", __("Are you sure you want to return the security?"), __("Security Returned successfully!"));
                });
            }
        }

        if (frm.doc.docstatus === 1 && frm.doc.state === "Security Returned") {
            const allowed_roles = ["Accounts Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
            if (user_has_access) {
                frm.add_custom_button(__('Submit Return Entry'), function() {
                    call_method(frm, "create_security_return_entry", {},
                    __("Bid Security Entry created successfully!"));
                }).addClass("btn-secondary");
            }
        }

        if (frm.doc.docstatus === 1 && frm.doc.state === "Performance Security Submitted") {
            const allowed_roles = ["Sales Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
            if (user_has_access) {
                frm.add_custom_button(__('Update Information'), function() {    
                    ['issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                        frm.set_df_property(field, 'allow_on_submit', true);
                });
                }, __('Update'));
            }
        }

	},

    opportunity(frm) {
        if (frm.doc.opportunity) {
            frappe.db.get_doc('Opportunity', frm.doc.opportunity).then(opportunity => {
                frm.set_value('customer', opportunity.customer_name || '');
                frm.set_value('project', opportunity.project || '');
                frm.set_value('currency', opportunity.currency || '');
                frm.set_value('company', opportunity.company || '');
            });
        } else {
            frm.set_value('customer', '');
            frm.set_value('project', '');
            frm.set_value('currency', '');
            frm.set_value('company', '');
        }
    }
    
});




function confirm_and_update_status(frm, new_status, confirm_message, success_message) {
    frappe.confirm(
        confirm_message,
        function() {
            call_method(frm, "update_doc_status", { new_status: new_status }, success_message);
        }
    );
}


function call_method(frm, method, args, success_message) {
    frappe.call({
        method: method,
        doc: frm.doc,
        args: args,
        callback: function(r) {
            if (r.message) {
                show_success_message(success_message);
                frm.reload_doc();
            }
        },
        error: function(err) {
            show_error_message(err.message);
        }
    });
}

function show_success_message(message) {
    frappe.show_alert({
        message: message,
        indicator: "green"
    });
}

function show_error_message(message) {
    frappe.msgprint({
        title: __("Error"),
        message: message || __("Backend Error: Check logs"),
        indicator: "red"
    });
}
