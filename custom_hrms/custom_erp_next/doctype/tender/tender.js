// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

const TenderStatus = {
    DRAFT: "Draft",
    BID_SUBMITTED: "Bid Submitted",
    AWARDED: "Awarded",
    REJECTED: "Rejected",
    REQUEST_INITIATED_FOR_SECURITY_BOND: "Request Initiated For Security Bond",
    CONVERTED_TO_PERFORMANCE_BOND: "Converted to Performance Bond",
    SECURITY_RETURNED: "Security Returned"
};

frappe.ui.form.on("Tender", {
    onload: function(frm) {
        // Log the logged-in user roles to the console
        console.log("Logged In User Roles Access:", frappe.user_roles);

        frm._all_required_detail_fields_filled = function() {
            return (
                !!frm.doc.amount &&
                !!frm.doc.type &&
                !!frm.doc.expiry_date &&
                !!frm.doc.bank &&
                !!frm.doc.reference_number &&
                !!frm.doc.issuing_date
            );
        };

    },

    after_save: function(frm) {
        if (frm.doc.docstatus === 0) {
            frappe.call({
                method: "frappe.client.submit",
                args: {
                    doc: frm.doc
                },
                callback: function(r) {
                    if (!r.exc) {
                        frappe.show_alert({
                            message: __("Tender submitted successfully!"),
                            indicator: "green"
                        });
                        frm.reload_doc();
                    }
                },
                error: function(err) {
                    frappe.msgprint({
                        title: __("Submission Failed"),
                        message: err.message,
                        indicator: "red"
                    });
                    frm.reload_doc();
                }
            });
        }
    },

    refresh: function(frm) {
        frm.clear_custom_buttons();
        // if (frm.doc.status === "Request Initiated For Security Bond") {
        //     frm.set_df_property('amount', 'read_only', 1);
        //     frm.set_df_property('amount', 'allow_on_submit', 0);
        //     frm.set_df_property('type', 'read_only', 1);
        //     frm.set_df_property('type', 'allow_on_submit', 0);
        //     frm.set_df_property('issuing_date', 'read_only', 1);
        //     frm.set_df_property('issuing_date', 'allow_on_submit', 0);
        //     frm.set_df_property('expiry_date', 'read_only', 1);
        //     frm.set_df_property('expiry_date', 'allow_on_submit', 0);
        //     frm.set_df_property('reference_number', 'read_only', 1);
        //     frm.set_df_property('reference_number', 'allow_on_submit', 0);
        //     frm.set_df_property('bank', 'read_only', 1);
        //     frm.set_df_property('bank', 'allow_on_submit', 0);
        // }
        if (frm.doc.docstatus === 1) {
            frm.set_df_property('issuing_date', 'read_only', 1);
            frm.set_df_property('expiry_date', 'read_only', 1);
            frm.set_df_property('reference_number', 'read_only', 1);
            frm.set_df_property('bank', 'read_only', 1);
            frm.set_df_property('amount', 'read_only', 1);
            frm.set_df_property('type', 'read_only', 1);
            //
            frm.set_df_property('', 'read_only', 1);
            frm.add_custom_button(__('Update Information'), function() {
            frm.set_df_property('issuing_date', 'read_only', 0);
            frm.set_df_property('expiry_date', 'read_only', 0);
            frm.set_df_property('reference_number', 'read_only', 0);
            }, __('Actions'));
            add_custom_buttons(frm);
        }
        if (frm.doc.status === TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND && !frm.details_updated) {
            ['amount','type', 'issuing_date', 'expiry_date', 'reference_number', 'bank'].forEach(field => {
            frm.set_df_property(field, 'read_only', 0);
            frm.set_df_property(field, 'allow_on_submit', 1);
            frm.set_df_property(field, 'reqd', 1);
            
            });
        }
        
    },

  


});



// Helper Functions
function add_custom_buttons(frm) {
    // No buttons if status is "Security Returned"
    if (frm.doc.status === TenderStatus.SECURITY_RETURNED) return;

    // Performance Bond button for bid security declaration (non-specific statuses)
    if (should_show_performance_bond_button(frm)) {
        add_performance_bond_button(frm);
    }

    // Buttons for "Awarded" status
    if (frm.doc.status === TenderStatus.AWARDED) {
        add_awarded_status_buttons(frm);
        return; // Prevent other buttons
    }

   

    // Status update buttons for "Bid Submitted"
    if (frm.doc.status === TenderStatus.BID_SUBMITTED) {
        add_bid_submitted_status_buttons(frm);
    }

    // Bid Security button for non-declaration cases
    if (should_show_bid_security_button(frm)) {
        add_bid_security_button(frm);
    }

    // Create Security Bond for declaration cases
    if (should_show_create_security_bond_button(frm)) {
        add_create_security_bond_button(frm);
    }

    // Bid Security for "Request Initiated For Security Bond" with details updated
    if (frm.doc.status === TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND && frm.doc.details_updated) {
        add_bid_security_button(frm);
    }

    // Security Refund for "Rejected"
    if (frm.doc.status === TenderStatus.REJECTED) {
        add_security_refund_button(frm);
    }
}

function add_awarded_status_buttons(frm) {
    // Only show these buttons to Sales Manager
    if (
        frm.doc.status === TenderStatus.REJECTED ||
        frm.doc.status === TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND
    ) return; // Do not show if Rejected or Request Initiated For Security Bond

    if (!frm.doc.performance_bond && !frm.doc.converted_to_performance ) {
        frm.add_custom_button(__('Performance Bond'), function() {
            create_new_document(frm, "Performance Bond", { "from_bid_security": frm.doc.name });
        }, __('Create'));
    }

    if (!frm.doc.converted_to_performance && !frm.doc.performance_bond) {
        frm.add_custom_button(__('Convert Security to Performance Bond'), function() {
            call_method(frm, "convert_security_to_performance_bond", {},
                __("Converted to Performance Bond successfully!"));
        }, __('Create'));
    }
    
}

function add_performance_bond_button(frm) {
    if (
        frm.doc.status === TenderStatus.REJECTED ||
        frm.doc.status === TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND
    ) return; // Do not show if Rejected or Request Initiated For Security Bond
    if(!frm.doc.performance_bond)
        frm.add_custom_button(__('Performance Bond'), function() {
            create_new_document(frm, "Performance Bond", { "from_bid_security": frm.doc.name });
        }, __('Create'));
}

function add_bid_submitted_status_buttons(frm) {
    // Only show these buttons to Sales Manager
        frm.add_custom_button(__('Awarded'), function() {
            confirm_and_update_status(frm, TenderStatus.AWARDED,
                __('Are you sure you want to mark this tender as Awarded?'),
                __("Clicked on Awarded"));
        }, __('Update Status'));

        frm.add_custom_button(__('Rejected'), function() {
            confirm_and_update_status(frm, TenderStatus.REJECTED,
                __('Are you sure you want to mark this tender as Rejected?'),
                __("Clicked on Rejected"));
        }, __('Update Status'));
    
}



function add_bid_security_button(frm) {
    // Show button only for "Accounts Manager"
        frm.add_custom_button(__('Bid Security'), function() {
            call_method(frm, "create_journal_entry", {}, 
                __("Journal Entry created successfully!"));
        }).addClass("btn-secondary");
}

function add_create_security_bond_button(frm) {
    frm.add_custom_button(__('Create Security Bond'), function() {
        frappe.confirm(
            __('Do you want to create a Security Bond?'),
            function() {
                call_method(frm, "create_security_bond_entry", {},
                    __("Security Bond created successfully!"));
            }
        );
    }, __('Create'));
}

function add_security_refund_button(frm) {
    frm.add_custom_button(__('Create Security Refund'), function() {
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

// Condition Helper Functions
function should_show_performance_bond_button(frm) {
    return (
        frm.doc.is_bid_security_declaration 
    );
}

function should_show_bid_security_button(frm) {
    return (
        frm.doc.status !== TenderStatus.BID_SUBMITTED &&
        frm.doc.status !== TenderStatus.REJECTED &&
        frm.doc.status !== TenderStatus.AWARDED &&
        !frm.doc.is_bid_security_declaration
    );
}

function should_show_create_security_bond_button(frm) {
    return (
        frm.doc.is_bid_security_declaration &&
        frm.doc.status !== TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND &&
        frm.doc.status !== TenderStatus.BID_SUBMITTED &&
        frm.doc.status !== TenderStatus.REJECTED
    );
}

// Utility Functions
function create_new_document(frm, doctype, route_options) {
    frappe.route_options = route_options;
    frappe.new_doc(doctype);
}

function confirm_and_update_status(frm, new_status, confirm_message, success_message) {
    frappe.confirm(
        confirm_message,
        function() {
            call_method(frm, "update_tender_status", { new_status: new_status }, success_message);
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

// // Helper function for standardized role checking
// function has_role(role) {
//     frappe.user_roles = frappe.user_roles || [];
//     return frappe.user_roles.includes(role);
// }