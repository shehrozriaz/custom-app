import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter


def after_install():
	"""Called after the app is installed"""
	add_tender_to_reference_type()
	add_performance_bond_to_reference_type()
	add_bid_security_to_je_reference_type()
	add_performance_security_to_je_reference_type()


def add_tender_to_reference_type():

	property_setter = frappe.db.get_value(
		"Property Setter",
		filters={
			"doc_type": "Journal Entry Account",
			"field_name": "reference_type", 
			"property": "options",
		},
	)

	if property_setter:
		property_setter_doc = frappe.get_doc("Property Setter", property_setter)
		
		if "Tender" not in property_setter_doc.value.split("\n"):
			property_setter_doc.value += "\n" + "Tender"
			property_setter_doc.save()
			frappe.msgprint("Added 'Tender' to existing Property Setter for Journal Entry Account reference_type")
	else:
		options = frappe.get_meta("Journal Entry Account").get_field("reference_type").options
		options += "\n" + "Tender"

		make_property_setter(
			"Journal Entry Account",
			"reference_type", 
			"options",
			options,
			"Text",
			validate_fields_for_doctype=False,
		)
		frappe.msgprint("Created new Property Setter to add 'Tender' to Journal Entry Account reference_type")

	frappe.clear_cache(doctype="Journal Entry Account")


def add_performance_bond_to_reference_type():

	property_setter = frappe.db.get_value(
		"Property Setter",
		filters={
			"doc_type": "Journal Entry Account",
			"field_name": "reference_type", 
			"property": "options",
		},
	)

	if property_setter:
		property_setter_doc = frappe.get_doc("Property Setter", property_setter)
		
		if "Performance Bond" not in property_setter_doc.value.split("\n"):
			property_setter_doc.value += "\n" + "Performance Bond"
			property_setter_doc.save()
			frappe.msgprint("Added 'Performance Bond' to existing Property Setter for Journal Entry Account reference_type")
	else:
		options = frappe.get_meta("Journal Entry Account").get_field("reference_type").options
		options += "\n" + "Performance Bond"

		make_property_setter(
			"Journal Entry Account",
			"reference_type", 
			"options",
			options,
			"Text",
			validate_fields_for_doctype=False,
		)
		frappe.msgprint("Created new Property Setter to add 'Performance Bond' to Journal Entry Account reference_type")

	frappe.clear_cache(doctype="Journal Entry Account")



def add_bid_security_to_je_reference_type():

	property_setter = frappe.db.get_value(
		"Property Setter",
		filters={
			"doc_type": "Journal Entry Account",
			"field_name": "reference_type", 
			"property": "options",
		},
	)

	if property_setter:
		property_setter_doc = frappe.get_doc("Property Setter", property_setter)
		
		if "Bid Security" not in property_setter_doc.value.split("\n"):
			property_setter_doc.value += "\n" + "Bid Security"
			property_setter_doc.save()
			frappe.msgprint("Added 'Bid Security' to existing Property Setter for Journal Entry Account reference_type")
	else:
		options = frappe.get_meta("Journal Entry Account").get_field("reference_type").options
		options += "\n" + "Bid Security"

		make_property_setter(
			"Journal Entry Account",
			"reference_type", 
			"options",
			options,
			"Text",
			validate_fields_for_doctype=False,
		)
		frappe.msgprint("Created new Property Setter to add 'Bid Security' to Journal Entry Account reference_type")

	frappe.clear_cache(doctype="Journal Entry Account")




def add_performance_security_to_je_reference_type():

	property_setter = frappe.db.get_value(
		"Property Setter",
		filters={
			"doc_type": "Journal Entry Account",
			"field_name": "reference_type", 
			"property": "options",
		},
	)

	if property_setter:
		property_setter_doc = frappe.get_doc("Property Setter", property_setter)
		
		if "Performance Security" not in property_setter_doc.value.split("\n"):
			property_setter_doc.value += "\n" + "Performance Security"
			property_setter_doc.save()
			frappe.msgprint("Added 'Performance Security' to existing Property Setter for Journal Entry Account reference_type")
	else:
		options = frappe.get_meta("Journal Entry Account").get_field("reference_type").options
		options += "\n" + "Performance Security"

		make_property_setter(
			"Journal Entry Account",
			"reference_type", 
			"options",
			options,
			"Text",
			validate_fields_for_doctype=False,
		)
		frappe.msgprint("Created new Property Setter to add 'Performance Security' to Journal Entry Account reference_type")

	frappe.clear_cache(doctype="Journal Entry Account")



if __name__ == "__main__":
	add_tender_to_reference_type()
	add_performance_bond_to_reference_type()
	add_bid_security_to_je_reference_type()
	add_performance_security_to_je_reference_type()
