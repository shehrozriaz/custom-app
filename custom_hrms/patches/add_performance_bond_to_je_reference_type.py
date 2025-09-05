import frappe

def execute():
    """Add Performance Bond to Journal Entry Account reference_type options"""
    
    doctype_doc = frappe.get_doc("DocType", "Journal Entry Account")
    
    for field in doctype_doc.fields:
        if field.fieldname == "reference_type":
            current_options = field.options or ""
            options_list = [opt.strip() for opt in current_options.split('\n') if opt.strip()]
            
            if "Performance Bond" not in options_list:
                options_list.append("Performance Bond")
                options_list.sort()
                field.options = '\n'.join(options_list)
                
                doctype_doc.save()
                
                print(f"Successfully added 'Performance Bond' to Journal Entry Account reference_type options")
                return