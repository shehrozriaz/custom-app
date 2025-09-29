// Copyright (c) 2025, Inara and contributors
// For license information, please see license.txt

frappe.ui.form.on("Bid Security", {
    refresh(frm) {
        const fields = ['amount', 'type', 'bank', 'issuing_date', 'expiry_date', 'security_reference_number'];
        
        // Utility functions
        const setRequired = (required = true) => {
            fields.forEach(field => frm.set_df_property(field, 'reqd', required ? 1 : 0));
        };

        const setReadOnly = (readonly = true) => {
            fields.forEach(field => frm.set_df_property(field, 'read_only', readonly ? 1 : 0));
        };

        const toggleSection = (show) => {
            frm.toggle_display('bid_security_information_section', show);
        };

        // --- Draft State (docstatus = 0) ---
        if (frm.doc.docstatus === 0) {
            toggleSection(!frm.doc.bid_declaration);
            setRequired(!frm.doc.bid_declaration);
        }

        // --- Submitted State (docstatus = 1) ---
        if (frm.doc.docstatus === 1) {
            // Case 1: Normal security, no declaration_to_security
            if (!frm.doc.declaration_to_security) {
                toggleSection(!frm.doc.bid_declaration);
                setReadOnly();
            }

            // Case 2: Declaration to Security + No state
            if (frm.doc.bid_declaration && frm.doc.declaration_to_security && !frm.doc.state) {
                toggleSection(true);
                setReadOnly();
                const allowed_roles = ["Accounts Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));

                if (user_has_access) {
                    frm.add_custom_button(__('Submit Entry'), () => {
                        call_method(frm, "create_security_entry", {}, __("Bid Security Entry created successfully!"));
                    }).addClass("btn-secondary");
                }
            }

            // Case 3: No declaration, no state
            if (!frm.doc.bid_declaration && !frm.doc.state) {
                const allowed_roles = ["Accounts Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
                if (user_has_access) {
                    frm.add_custom_button(__('Submit Entry'), () => {
                        call_method(frm, "create_security_entry", {}, __("Bid Security Entry created successfully!"));
                    }).addClass("btn-secondary");
                }
            }

            // Case 4: Bid Entry Recorded
            if (frm.doc.state === "Bid Entry Recorded") {
                const allowed_roles = ["Sales Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));

                if (user_has_access) {
                    console.log("User has access to update information", frappe.user_roles );
                    frm.add_custom_button(__('Update Information'), () => {
                        ['issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
                            frm.set_df_property(field, 'reqd', 1);
                            frm.set_df_property(field, 'read_only', 0);
                        });
                    }, __('Update'));

                    frm.add_custom_button(__('Awarded'), () => {
                        confirm_and_update_status(frm, 'Awarded',
                            __('Are you sure you want to mark this tender as Awarded?'),
                            __("Clicked on Awarded"));
                    }, __('Update Status'));

                    frm.add_custom_button(__('Rejected'), () => {
                        confirm_and_update_status(frm, 'Rejected',
                            __('Are you sure you want to mark this tender as Rejected?'),
                            __("Clicked on Rejected"));
                    }, __('Update Status'));
                }
            }


            // Case 5: Awarded / Rejected → Security Returned
            if ((frm.doc.state === "Awarded" || frm.doc.state === "Rejected") &&
                frm.doc.amount && frm.doc.bank && frm.doc.issuing_date && frm.doc.expiry_date) {

                const allowed_roles = ["Sales Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));

                if (user_has_access) {
                    frm.add_custom_button(__('Bid Return Record Entry'), () => {
                        confirm_and_update_status(frm, 'Security Returned',
                            __('Are you sure you want to request Finance Team to make Bid Return Entry?'),
                            __("Clicked on Awarded"));
                    }, __('Action'));
                }
            }


            // Case 6: No state, but has declaration
            if (!frm.doc.state && frm.doc.bid_declaration && !frm.doc.declaration_to_security) {
                const allowed_roles = ["Sales Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));

                if (user_has_access) {
                    frm.add_custom_button(__('Awarded'), () => {
                        confirm_and_update_status(frm, 'Awarded',
                            __('Are you sure you want to mark this tender as Awarded?'),
                            __("Clicked on Awarded"));
                    }, __('Update Status'));

                    frm.add_custom_button(__('Rejected'), () => {
                        confirm_and_update_status(frm, 'Rejected',
                            __('Are you sure you want to mark this tender as Rejected?'),
                            __("Clicked on Rejected"));
                    }, __('Update Status'));
                }
            }


            // Case 7: Security Returned → Refund
            if (frm.doc.state === "Security Returned") {
                fields.forEach(field => frm.set_df_property(field, 'read_only', 1));
                const allowed_roles = ["Accounts Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
                if (user_has_access) {
                    frm.add_custom_button(__('Create Security Refund Entry'), () => {
                        frappe.prompt([{
                            fieldname: 'posting_date',
                            label: __('Posting Date'),
                            fieldtype: 'Date',
                            reqd: 1,
                            default: frappe.datetime.get_today()
                        }], values => {
                            call_method(frm, "create_security_refund_entry", { posting_date: values.posting_date },
                                __("Security Refund Entry created successfully!"));
                        });
                    }).addClass("btn-warning");
                }
            }

            // Case 8: Awarded → Convert to Performance Bond
            if (frm.doc.state === "Awarded" && !(frm.doc.bid_declaration && !frm.doc.declaration_to_security)) {
                const allowed_roles = ["Sales Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
                if (user_has_access) {
                frm.add_custom_button(__('Convert to Performance Bond'), () => {
                    frappe.confirm(__('Are you sure you want to Convert Bid Security to Performance Security?'), () => {
                        call_method(frm, "update_doc_status", { new_status: 'Converted to Performance Bond' },
                            __("Bid Security Converted to Performance Bond"));
                    });
                }, __('Convert'));
            }
            }

            // Case 9: Converted to Performance Bond → Create Performance Security
            if (frm.doc.state === "Converted to Performance Bond") {
            const allowed_roles = ["Sales Manager", "System Manager"];
            const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));

            if (user_has_access) {
                frm.add_custom_button(__('Performance Security'), () => {
                    frappe.call({
                        method: "frappe.client.get_list",
                        args: {
                            doctype: "Performance Security",
                            filters: { bid_security: frm.doc.name },
                            fields: ["name"]
                        },
                        callback: function (r) {
                            if (r.message && r.message.length > 0) {
                                frappe.set_route("Form", "Performance Security", r.message[0].name);
                            } else {
                                frappe.confirm(
                                    __('Are you sure you want to Create Performance Security from this Bid Security?'),
                                    () => {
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
                                            bid_security_attachment: frm.doc.securiry_attachment,
                                            bid_security: frm.doc.name
                                        });
                                    }
                                );
                            }
                        }
                    });
                }, __('Create'));
            }
        }


            // Case 10: Fill missing info
            if (frm.doc.bid_declaration && !frm.doc.declaration_to_security && !["Rejected", "Awarded"].includes(frm.doc.state)) {
                const allowed_roles = ["Sales Manager", "System Manager"];
                const user_has_access = allowed_roles.some(role => frappe.user_roles.includes(role));
                if (user_has_access) {
                frm.add_custom_button(__('Update Information'), () => {
                        toggleSection(true);
                        setRequired();
                        setReadOnly(false);
                    }, __('Fill Information'));
                }
            }
        }
    },

    bid_declaration(frm) {
        if (frm.doc.docstatus === 0) {
            frm.toggle_display('bid_security_information_section', !frm.doc.bid_declaration);
            frm.fields_dict['amount'].refresh(); 
        }

        if (frm.doc.bid_declaration) {
            frm.toggle_display('bid_security_information_section', false);
            ['amount', 'type', 'bank', 'issuing_date', 'expiry_date', 'security_reference_number'].forEach(field => {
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


// ---------------- Helper Functions ----------------//

function confirm_and_update_status(frm, new_status, confirm_message, success_message) {
    frappe.confirm(confirm_message, () => {
        call_method(frm, "update_doc_status", { new_status }, success_message);
    });
}

function call_method(frm, method, args, success_message) {
    frappe.call({
        method,
        doc: frm.doc,
        args,
        callback: (r) => {
            if (r.message) {
                show_success_message(success_message);
                frm.reload_doc();
            }
        },
        error: (err) => {
            show_error_message(err.message);
        }
    });
}

function show_success_message(message) {
    frappe.show_alert({ message, indicator: "green" });
}

function show_error_message(message) {
    frappe.msgprint({
        title: __("Error"),
        message: message || __("Backend Error: Check logs"),
        indicator: "red"
    });
}
