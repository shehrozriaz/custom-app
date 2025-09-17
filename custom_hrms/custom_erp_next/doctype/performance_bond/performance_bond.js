// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

// Performance Bond Status Constants
const PerformanceBondStatus = {
    PERFORMANCE_BOND_INITIATED: "Performance Bond Initiated",
    PERFORMANCE_BOND_SUBMITTED: "Performance Bond Submitted",
    REQUESTED_SECURITY_BOND_RETURN: "Requested Security Bond Return",
    SECURITY_BOND_RETURNED: "Security Bond Returned",
    REQUESTED_PERFORMANCE_BOND_RETURN: "Requested Performance Bond Return",
    PERFORMANCE_BOND_RETURNED: "Performance Bond Returned",
    CONVERTED_TO_PERFORMANCE: "Converted to Performance"
};

frappe.ui.form.on("Performance Bond", {
    refresh(frm) {
        frm.add_custom_button(__('Update Information'), function() {
            frm.set_df_property('issuing_date', 'read_only', 0);
            frm.set_df_property('expiry_date', 'read_only', 0);
            frm.set_df_property('reference_number', 'read_only', 0);
        }, __('Actions'));
        if (frm.doc.docstatus !== 1) return;
        add_custom_buttons(frm);
    },

    from_bid_security(frm) {
        if (frm.doc.from_bid_security) {
            fetch_tender_details(frm);
        }
    }

});

function add_custom_buttons(frm) {
    // Only show "Performance Bond Entry" to Accounts Manager
    frappe.user_roles = frappe.user_roles || [];
    if (
        frm.doc.status === PerformanceBondStatus.PERFORMANCE_BOND_INITIATED &&
        frappe.user_roles.includes("Accounts Manager")
    ) {
        frm.add_custom_button(__('Performance Bond Entry'), function () {
            call_method(frm, 'create_performance_bond', {
                docname: frm.doc.name
            });
        }, __("Create"));
    }

    // Only show "Request Security Return" to Sales Manager
    if (
        frm.doc.has_bid_security === 1 &&
        frm.doc.status === PerformanceBondStatus.PERFORMANCE_BOND_SUBMITTED &&
        frappe.user_roles.includes("Sales Manager")
    ) {
        frm.add_custom_button(__('Request Security Return'), function () {
            call_method(frm, 'request_security_bond_return', {
                docname: frm.doc.name
            });
        }, __("Create"));
    }

    // Only show "Record Security Bond Return" to Accounts Manager
    if (
        frm.doc.status === PerformanceBondStatus.REQUESTED_SECURITY_BOND_RETURN &&
        frappe.user_roles.includes("Accounts Manager")
    ) {
        frm.add_custom_button(__('Record Security Bond Return'), function () {
            frappe.prompt([
                {
                    fieldname: 'posting_date',
                    label: __('Posting Date'),
                    fieldtype: 'Date',
                    reqd: 1,
                    default: frappe.datetime.get_today()
                }
            ], function(values) {
                call_method(frm, 'record_security_bond_return', {
                    posting_date: values.posting_date
                });
            }, __('Record Security Bond Return'));
        }, __("Create"));
    }

    // Performance Bond Return buttons
    const showPerformanceBondReturnRequest = 
        frm.doc.status === PerformanceBondStatus.SECURITY_BOND_RETURNED || 
        (frm.doc.has_bid_security === 0 && frm.doc.status === PerformanceBondStatus.PERFORMANCE_BOND_SUBMITTED) ||
        frm.doc.status === PerformanceBondStatus.CONVERTED_TO_PERFORMANCE;

    if (
        showPerformanceBondReturnRequest &&
        frappe.user_roles.includes("Sales Manager")
    ) {
        frm.add_custom_button(__('Request Performance Bond Return Entry'), function () {
            call_method(frm, 'request_performance_bond_return_entry', {
                docname: frm.doc.name
            });
        }, __("Create"));
    }

    // Only show "Record Performance Bond Returned" to Accounts Manager
    if (
        frm.doc.status === PerformanceBondStatus.REQUESTED_PERFORMANCE_BOND_RETURN &&
        frappe.user_roles.includes("Accounts Manager")
    ) {
        frm.add_custom_button(__('Record Performance Bond Returned'), function () {
            frappe.prompt([
                {
                    fieldname: 'posting_date',
                    label: __('Posting Date'),
                    fieldtype: 'Date',
                    reqd: 1,
                    default: frappe.datetime.get_today()
                }
            ], function(values) {
                call_method(frm, 'record_performance_bond_returned', {
                    posting_date: values.posting_date
                });
            }, __('Record Performance Bond Returned'));
        }, __("Create"));
    }
}

function call_method(frm, method, args) {
    frm.call(method, args, function(r) {
        if (r.exc) {
            show_error_message();
        }
        frm.refresh();
    });
}

function show_error_message() {
    frappe.msgprint({
        title: __("Error"),
        message: __("Backend Error: Check logs"),
        indicator: "red"
    });
}

function fetch_tender_details(frm) {
    frappe.call({
        method: "frappe.client.get",
        args: {
            doctype: "Tender",
            name: frm.doc.from_bid_security
        },
        callback: function(r) {
            if (r.message) {
                populate_tender_fields(frm, r.message);
            }
        },
        error: function(err) {
            frappe.msgprint({
                title: __("Error"),
                message: __("Could not fetch tender details"),
                indicator: "red"
            });
        }
    });
}

function populate_tender_fields(frm, tender) {
    const field_mappings = {
        'from_opportunity': tender.from_opportunity,
        'customer_name': tender.customer_name,
        'project': tender.project,
        'company': tender.company,
        'currency': tender.currency,
        'has_bid_security': tender.has_security_bond_entry
    };

    Object.entries(field_mappings).forEach(([field, value]) => {
        frm.set_value(field, value);
    });
}
