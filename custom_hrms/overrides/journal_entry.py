import frappe
from frappe.model.meta import get_meta


def ensure_tender_in_reference_type(doc, method):
	"""
	Dynamically add 'Tender' to reference_type options in Journal Entry Account
	if it doesn't already exist
	"""
	try:
		# For each child account in the journal entry
		for account in doc.get("accounts", []):
			if hasattr(account, "reference_type") and account.reference_type == "Tender":
				# Get the meta for Journal Entry Account child table
				jea_meta = get_meta("Journal Entry Account")
				
				# Find the reference_type field
				reference_type_field = None
				for field in jea_meta.fields:
					if field.fieldname == "reference_type":
						reference_type_field = field
						break
				
				if not reference_type_field:
					continue
				
				# Check current options
				current_options = reference_type_field.options or ""
				options_list = [opt.strip() for opt in current_options.split("\n") if opt.strip()]
				
				# Add Tender if not present
				if "Tender" not in options_list:
					options_list.append("Tender")
					# Update the field options in memory
					new_options = "\n".join(options_list)
					reference_type_field.options = new_options
					
					# Override the validation for this specific account
					account._skip_reference_type_validation = True
			
	except Exception as e:
		# Log the error but don't break the flow
		frappe.log_error(f"Error in ensure_tender_in_reference_type: {str(e)}", "Tender Reference Type Hook")


# Monkey patch to override validation for Journal Entry Account
def patch_journal_entry_account_validation():
	"""Patch the JournalEntryAccount validation to allow Tender"""
	try:
		from erpnext.accounts.doctype.journal_entry_account.journal_entry_account import JournalEntryAccount
		
		# Store original validation method
		original_validate_selects = JournalEntryAccount._validate_selects if hasattr(JournalEntryAccount, '_validate_selects') else None
		
		def patched_validate_selects(self):
			"""Override _validate_selects to allow Tender in reference_type"""
			if hasattr(self, '_skip_reference_type_validation') and self._skip_reference_type_validation:
				# Skip validation for this specific instance
				return
			
			# Check if this is reference_type field and value is Tender
			if hasattr(self, 'reference_type') and self.reference_type == "Tender":
				# Temporarily add Tender to meta options
				meta = self.meta
				for field in meta.fields:
					if field.fieldname == "reference_type":
						original_options = field.options
						if "Tender" not in (original_options or ""):
							options_list = [opt.strip() for opt in (original_options or "").split("\n") if opt.strip()]
							options_list.append("Tender")
							field.options = "\n".join(options_list)
							
							# Call original validation
							if original_validate_selects:
								original_validate_selects(self)
							else:
								super(JournalEntryAccount, self)._validate_selects()
							
							# Restore original options
							field.options = original_options
							return
			
			# Call original validation for other cases
			if original_validate_selects:
				original_validate_selects(self)
			else:
				super(JournalEntryAccount, self)._validate_selects()
		
		# Apply the patch
		JournalEntryAccount._validate_selects = patched_validate_selects
		
	except ImportError:
		# JournalEntryAccount might not be available in some contexts
		pass
	except Exception as e:
		frappe.log_error(f"Error in patching JournalEntryAccount: {str(e)}", "Tender Validation Patch")


# Apply the patch when module is imported
patch_journal_entry_account_validation()
