import frappe


def add_tender_to_reference_type():
	"""
	Add 'Tender' to the reference_type field options in Journal Entry Account
	"""
	try:
		doctype_doc = frappe.get_doc("DocType", "Journal Entry Account")
		
		reference_type_field = None
		for field in doctype_doc.fields:
			if field.fieldname == "reference_type":
				reference_type_field = field
				break
		
		current_options = reference_type_field.options or ""
		options_list = [opt.strip() for opt in current_options.split("\n") if opt.strip()]
		
		if "Tender" not in options_list:
			options_list.append("Tender")
			new_options = "\n".join(options_list)
			
			reference_type_field.options = new_options
			
			doctype_doc.flags.ignore_validate = True
			doctype_doc.save()
			
			frappe.clear_cache(doctype="Journal Entry Account")
			
			frappe.msgprint("Successfully added 'Tender' to Journal Entry Account reference_type options")
			
		else:
			frappe.msgprint("'Tender' already exists in reference_type options")
			
	except Exception as e:
		frappe.log_error(f"Error adding Tender to reference_type: {str(e)}", "Add Tender Script")
		frappe.throw(f"Error: {str(e)}")


if __name__ == "__main__":
	add_tender_to_reference_type()