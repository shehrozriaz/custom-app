// Copyright (c) 2025, Inara
// For license information, please see license.txt

const PERFORMANCE_BOND_STATUS = {
    INITIATED: "Performance Bond Initiated",
    SUBMITTED: "Performance Bond Submitted",
    REQUEST_SECURITY_RETURN: "Requested Security Bond Return",
    SECURITY_RETURNED: "Security Bond Returned",
    REQUEST_PERFORMANCE_RETURN: "Requested Performance Bond Return",
    PERFORMANCE_RETURNED: "Performance Bond Returned",
    CONVERTED_TO_PERFORMANCE: "Converted to Performance"
};


frappe.ui.form.on("Performance Bond", {
    refresh(frm) {
        add_update_button(frm);

        if (frm.doc.docstatus !== 1) return;

        add_custom_buttons(frm);
        toggle_fields_for_converted(frm);

        if (frm.doc.status === "Performance Bond Initiated" || "Performance Bond Returned")  {
            frm.set_df_property("issuing_date", "read_only", 1);
            frm.set_df_property("expiry_date", "read_only", 1);
            frm.set_df_property("reference_number", "read_only", 1);
        }
    },

    from_bid_security(frm) {
        if (frm.doc.from_bid_security) {
            fetch_tender_details(frm);
        }
    }


});

function add_update_button(frm) {
    frm.add_custom_button(__('Update Information'), () => {
        set_fields_readonly(frm, [
            'issuing_date',
            'expiry_date',
            'reference_number'
        ], false);
    }, __('Actions'));
}

function add_custom_buttons(frm) {
    const { status, has_bid_security } = frm.doc;

    // Accounts Manager: Create Performance Bond Entry
    if (status === PERFORMANCE_BOND_STATUS.INITIATED && user_has_role("Accounts Manager")) {
        add_button(frm, "Performance Bond Entry", "create_performance_bond", { docname: frm.doc.name });
    }

    // Sales Manager: Request Security Return
    if (has_bid_security && status === PERFORMANCE_BOND_STATUS.SUBMITTED && user_has_role("Sales Manager")) {
        add_button(frm, "Request Security Return", "request_security_bond_return", { docname: frm.doc.name });
    }

    // Accounts Manager: Record Security Bond Return
    if (status === PERFORMANCE_BOND_STATUS.REQUEST_SECURITY_RETURN && user_has_role("Accounts Manager")) {
        add_prompt_button(frm, "Record Security Bond Return", "record_security_bond_return");
    }

    // Sales Manager: Request Performance Bond Return
    const can_request_performance_return =
        status === PERFORMANCE_BOND_STATUS.SECURITY_RETURNED ||
        (!has_bid_security && status === PERFORMANCE_BOND_STATUS.SUBMITTED) ||
        status === PERFORMANCE_BOND_STATUS.CONVERTED_TO_PERFORMANCE;

    if (can_request_performance_return && user_has_role("Sales Manager")) {
        add_button(frm, "Request Performance Bond Return Entry", "request_performance_bond_return_entry", { docname: frm.doc.name });
    }

    // Accounts Manager: Record Performance Bond Returned
    if (status === PERFORMANCE_BOND_STATUS.REQUEST_PERFORMANCE_RETURN && user_has_role("Accounts Manager")) {
        add_prompt_button(frm, "Record Performance Bond Returned", "record_performance_bond_returned");
    }
}

function add_button(frm, label, method, args) {
    frm.add_custom_button(__(label), () => call_method(frm, method, args), __("Create"));
}

function add_prompt_button(frm, label, method) {
    frm.add_custom_button(__(label), () => {
        frappe.prompt([{
            fieldname: 'posting_date',
            label: __('Posting Date'),
            fieldtype: 'Date',
            reqd: 1,
            default: frappe.datetime.get_today()
        }], values => {
            call_method(frm, method, { posting_date: values.posting_date });
        }, __(label));
    }, __("Create"));
}

function call_method(frm, method, args) {
    frm.call(method, args)
        .then(() => frm.refresh())
        .catch(show_error_message);
}

function show_error_message() {
    frappe.msgprint({
        title: __("Error"),
        message: __("Backend Error: Check logs"),
        indicator: "red"
    });
}

function user_has_role(role) {
    return (frappe.user_roles || []).includes(role);
}

function set_fields_readonly(frm, fields, readonly = true) {
    fields.forEach(field => frm.set_df_property(field, 'read_only', readonly ? 1 : 0));
}

function set_fields_hidden(frm, fields, hidden = true) {
    fields.forEach(field => frm.set_df_property(field, 'hidden', hidden ? 1 : 0));
}


function fetch_tender_details(frm) {
    frappe.call({
        method: "frappe.client.get",
        args: { doctype: "Tender", name: frm.doc.from_bid_security },
        callback: r => {
            if (r.message) {
                populate_tender_fields(frm, r.message);

                if (r.message.converted_to_performance === 1) {
                    set_fields_readonly(frm, [
                        'amount', 'issuing_date', 'expiry_date',
                        'reference_number', 'issuing_bank', 'type'
                    ]);
                }
            }
        },
        error: () => {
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
        from_opportunity: tender.from_opportunity,
        customer_name: tender.customer_name,
        project: tender.project,
        company: tender.company,
        currency: tender.currency,
        has_bid_security: tender.has_security_bond_entry
    };

    Object.entries(field_mappings).forEach(([field, value]) => frm.set_value(field, value));
}

function toggle_fields_for_converted(frm) {
    if (frm.doc.status === PERFORMANCE_BOND_STATUS.CONVERTED_TO_PERFORMANCE) {
        set_fields_hidden(frm, [
            'amount', 'issuing_date', 'expiry_date',
            'reference_number', 'issuing_bank', 'type'
        ]);
    }
}
