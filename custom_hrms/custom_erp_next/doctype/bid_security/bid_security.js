// // Copyright (c) 2025, Inara and contributors
// // For license information, please see license.txt

frappe.ui.form.on("Bid Security", {
    refresh(frm) {
             
        if (frm.doc.docstatus === 0) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'reqd', 1);
            });
        }

        if (frm.doc.docstatus === 0 && frm.doc.bid_declaration) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'reqd', 0);
            });
        }

        if (frm.doc.docstatus === 1 && !frm.doc.declaration_to_security) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'read_only', 1);
            });
        }

        if (frm.doc.docstatus === 1 && frm.doc.bid_declaration && frm.doc.declaration_to_security && (!frm.doc.state || frm.doc.state === "")) {
            frm.toggle_display('bid_security_information_section', true);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'read_only', 1);
            });

            frm.add_custom_button(__('Submit Entry'), function() {
				call_method(frm, "create_security_entry", {}, 
				__("Bid Security Entry created successfully!"));
			}).addClass("btn-secondary");
            return;
        }


        if (frm.doc.docstatus === 1 && (!frm.doc.state || frm.doc.state === "") && !frm.doc.bid_declaration) {
            	frm.add_custom_button(__('Submit Entry'), function() {
				call_method(frm, "create_security_entry", {}, 
				__("Bid Security Entry created successfully!"));
			}).addClass("btn-secondary");
        }

        // Awarded / Rejected Buttons

        if (frm.doc.docstatus === 1 && frm.doc.state === "Bid Entry Recorded") {
            frm.add_custom_button(__('Update Information'), function() {    
            ['issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'reqd', 1);
                frm.set_df_property(field, 'read_only', 0);
            });
        }, __('Update'));
        }

        if ( frm.doc.docstatus === 1 && frm.doc.state === "Bid Entry Recorded") {
             frm.add_custom_button(__('Awarded'), function() {
            confirm_and_update_status(frm, 'Awarded',
                __('Are you sure you want to mark this tender as Awarded?'),
                __("Clicked on Awarded"));
        }, __('Update Status'));

        frm.add_custom_button(__('Rejected'), function() {
            confirm_and_update_status(frm, 'Rejected',
                __('Are you sure you want to mark this tender as Rejected?'),
                __("Clicked on Rejected"));
        }, __('Update Status'));
        }

        if (frm.doc.docstatus === 1 && (frm.doc.state == "Awarded" || frm.doc.state == "Rejected") && frm.doc.declaration_to_security && frm.doc.bid_declaration) {
            frm.add_custom_button(__('Bid Return Record Entry'), function() {
            confirm_and_update_status(frm, 'Security Returned',
                __('Are you sure you want to request Finance Team to make Bid Return Entry?'),
                    __("Clicked on Awarded"));
        }, __('Action'));
    }

    if (frm.doc.docstatus === 1 && (frm.doc.state == "Awarded" || frm.doc.state == "Rejected") && !frm.doc.declaration_to_security && !frm.doc.bid_declaration) {
            frm.add_custom_button(__('Bid Return Record Entry'), function() {
            confirm_and_update_status(frm, 'Security Returned',
                __('Are you sure you want to request Finance Team to make Bid Return Entry?'),
                    __("Clicked on Awarded"));
        }, __('Action'));
    }


    if ( frm.doc.docstatus === 1 && (!frm.doc.state || frm.doc.state === "") && frm.doc.bid_declaration && !frm.doc.declaration_to_security) {
             frm.add_custom_button(__('Awarded'), function() {
            confirm_and_update_status(frm, 'Awarded',
                __('Are you sure you want to mark this tender as Awarded?'),
                __("Clicked on Awarded"));
        }, __('Update Status'));

        frm.add_custom_button(__('Rejected'), function() {
            confirm_and_update_status(frm, 'Rejected',
                __('Are you sure you want to mark this tender as Rejected?'),
                __("Clicked on Rejected"));
        }, __('Update Status'));
        }


         if (frm.doc.docstatus === 1 && frm.doc.state === "Security Returned") {
           frm.add_custom_button(__('Create Security Refund Entry'), function() {
                frappe.prompt([
                    {
                        fieldname: 'posting_date',
                        label: __('Posting Date'),
                        fieldtype: 'Date',
                        reqd: 1,
                        default: frappe.datetime.get_today()
                    }
                ], function(values) {
                    call_method(frm, "create_security_refund_entry", {
                        posting_date: values.posting_date
                    }, __("Security Refund Entry created successfully!"));
                }, __(''));
            }).addClass("btn-warning");
        }

        if (frm.doc.docstatus === 1 && frm.doc.state === "Awarded" && !(frm.doc.bid_declaration && !frm.doc.declaration_to_security)) {
            frm.add_custom_button(__('Convert to Performance Bond'), function() {
            frappe.confirm(
                __('Are you sure you want to Convert Bid Security to Performance Security?'),
                function() {
                call_method(frm, "update_doc_status", { new_status: 'Converted to Performance Bond' },
                    __("Bid Security Converted to Performance Bond"));
                }
            );
            }, __('Convert'));
        }


        if (frm.doc.docstatus === 1 && frm.doc.state === "Converted to Performance Bond") {
    frm.add_custom_button(__('Performance Security'), function() {
        frappe.confirm(
            __('Are you sure you want to Create Performance Security from this Bid Security?'),
            function() {
                frappe.new_doc("Performance Security", {
                    customer: frm.doc.customer,
                    opportunity: frm.doc.opportunity,
                    project: frm.doc.project,
                    company: frm.doc.company,
                    currency: frm.doc.currency,
                    amount: frm.doc.amount,
                    type: frm.doc.type,
                    issuing_date: frm.doc.issuing_date,
                    expiry_date: frm.doc.expiry_date,
                    bank: frm.doc.bank,
                    security_reference_number: frm.doc.security_reference_number,
                    bid_securiry_attachment: frm.doc.securiry_attachment,
                    bid_security: frm.doc.name
                });
            }
        );
    }, __('Create'));
}


        if (frm.doc.docstatus === 1 && !frm.doc.declaration_to_security && frm.doc.bid_declaration && frm.doc.state !== "Rejected" && frm.doc.state !== "Awarded") { {
            frm.add_custom_button(__('Update Information'), function() {    
            frm.toggle_display('bid_security_information_section', true);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'reqd', 1);
                frm.set_df_property(field, 'read_only', 0);
            });
        }, __('Fill Information'));
        }


        
    }

    },

    bid_declaration(frm) {
        if (frm.doc.docstatus === 0) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
        }

        if (frm.doc.bid_declaration) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
            ['amount', 'type', 'bank' ,  'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                frm.set_df_property(field, 'reqd', 0);
            });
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
