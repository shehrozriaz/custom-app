frappe.listview_settings['Import Item'] = {
    add_fields: ["docstatus", "reference_document", "attach_file", "creation"],
    
    get_indicator: function(doc) {
        if (doc.docstatus == 0) {
            return [__("Draft"), "red", "docstatus,=,0"];
        } else if (doc.docstatus == 1) {
            return [__("Submitted"), "green", "docstatus,=,1"];
        } else if (doc.docstatus == 2) {
            return [__("Cancelled"), "red", "docstatus,=,2"];
        }
    },
    
    formatters: {
        docstatus: function(value) {
            if (value == 0) {
                return '<span class="label label-warning">Draft</span>';
            } else if (value == 1) {
                return '<span class="label label-success">Submitted</span>';
            } else if (value == 2) {
                return '<span class="label label-danger">Cancelled</span>';
            }
            return value;
        }
    },
    
    filters: [
        {
            fieldname: 'docstatus',
            label: __('Status'),
            fieldtype: 'Select',
            options: [
                { value: '', label: __('All') },
                { value: '0', label: __('Draft') },
                { value: '1', label: __('Submitted') },
                { value: '2', label: __('Cancelled') }
            ],
            default: ''
        }
    ],
    
    onload: function(listview) {
        // Add custom button to view import logs
        listview.page.add_menu_item(__("View Import Logs"), function() {
            frappe.set_route("List", "Import Item Log");
        });
        
        // Add bulk actions for submitted documents
        listview.page.add_actions_menu_item(__("View Selected Logs"), function() {
            let selected_docs = listview.get_checked_items();
            if (selected_docs.length > 0) {
                let import_items = selected_docs.map(doc => doc.name);
                frappe.set_route("List", "Import Item Log", {"import_item": ["in", import_items]});
            } else {
                frappe.msgprint(__("Please select at least one document"));
            }
        });
    }
};
