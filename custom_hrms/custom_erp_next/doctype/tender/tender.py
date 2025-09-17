# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import nowdate
from typing import TYPE_CHECKING, Optional, List, Dict, Any
import traceback

if TYPE_CHECKING:
	from frappe.types import DF


class TenderStatus:
	"""Constants for tender status values"""
	BID_SUBMITTED = "Bid Submitted"
	AWARDED = "Awarded"
	REJECTED = "Rejected"
	SECURITY_RETURNED = "Security Returned"
	REQUEST_INITIATED_FOR_SECURITY_BOND = "Request Initiated For Security Bond"
	CONVERTED_TO_PERFORMANCE_BOND = "Converted to Performance Bond"

	@classmethod
	def get_valid_statuses(cls) -> List[str]:
		"""Get list of all valid status values"""
		return [
			cls.BID_SUBMITTED,
			cls.AWARDED,
			cls.REJECTED,
			cls.SECURITY_RETURNED,
			cls.REQUEST_INITIATED_FOR_SECURITY_BOND,
			cls.CONVERTED_TO_PERFORMANCE_BOND,
		]


class Tender(Document):
	if TYPE_CHECKING:
		status: DF.Literal[
			"",
			"Bid Submitted",
			"Awarded", 
			"Rejected",
			"Security Returned",
			"Request Initiated For Security Bond",
			"Converted to Performance Bond",
		]
		customer_name: DF.Link
		company: DF.Link
		amount: DF.Currency
		account: DF.Link
		bank: DF.Link
		type: DF.Literal["", "Pay Order", "Bank Guarantee", "Draft"]
		validity: DF.Date
		reference_number: DF.Data
		is_bid_security_declaration: DF.Check
		has_security_bond_entry: DF.Check
		details_updated: DF.Check
		performance_bond: DF.Check

	def before_submit(self):
		self._validate_customer_name()
		self._validate_bid_security_fields()

	def on_update_after_submit(self):
		if self.docstatus == 1:
			if self.is_bid_security_declaration:
				required_fields = [
					("type", "Type"),
					("issuing_date", "Issuing Date"),
					("expiry_date", "Expiry Date"),
					("bank", "Bank"),
					("reference_number", "Reference Number"),
				]
				missing = [label for field, label in required_fields if not self.get(field)]
				if missing:
					frappe.throw(
						f"Please fill all required fields before updating: {', '.join(missing)}"
					)
				else:
					if not self.details_updated:  
						self.db_set("details_updated", 1, update_modified=False)
						frappe.msgprint("Details updated successfully!")
					self.reload()

		bid_security_log = self.append("bid_security_log_table", {
			"tender": self.name,
			"customer_name": self.customer_name,
			"amount": self.amount,
			"type": self.type,
			"issuing_date": self.issuing_date,
			"expiry_date": self.expiry_date,
			"bank": self.bank,
			"reference_number": self.reference_number
		})
		bid_security_log.db_insert()

	def _validate_customer_name(self):
		if not self.customer_name:
			frappe.throw("Customer Name is required.")

	def _validate_bid_security_fields(self):
		if self.is_bid_security_declaration:
			required_fields = ["declaration_posting_date", "declaration_reference_no"]
			missing = [f for f in required_fields if not self.get(f)]
			if missing:
				frappe.throw(f"Please fill all required fields for bid security declaration: {', '.join(missing)}")
			
		if not self.is_bid_security_declaration:
			required_fields = ["amount", "type", "issuing_date","expiry_date", "bank", "reference_number"]
			missing = [f for f in required_fields if not self.get(f)]
			if missing:
				frappe.throw(f"Please fill all required fields: {', '.join(missing)}")

	def _validate_journal_entry_requirements(self):
		validations = [
			(self.amount, "Amount is required to create Journal Entry"),
			(self.company, "Company is required to create Journal Entry"),
			(self.account, "Account is required to create Journal Entry"),
			(self.bank, "Bank is required to create Journal Entry"),
		]
		
		for field_value, error_message in validations:
			if not field_value:
				frappe.throw(error_message)

	def _validate_account_company(self):
		account_company = frappe.db.get_value("Account", self.account, "company")
		if account_company != self.company:
			frappe.throw(f"Account {self.account} does not belong to company {self.company}")

	def _get_bank_account(self) -> Optional[str]:
		"""Get bank account for the selected bank"""
		bank_accounts = frappe.get_all(
			"Bank Account",
			fields=["account"],
			filters={
				"is_company_account": 1,
				"name": self.bank
			}
		)
		return bank_accounts[0]["account"] if bank_accounts else self.bank

	@frappe.whitelist()
	def update_tender_status(self, new_status: str) -> bool:
		"""Update tender status with validation"""
		try:
			if new_status not in TenderStatus.get_valid_statuses():
				frappe.throw(f"Invalid status. Valid options are: {', '.join(TenderStatus.get_valid_statuses())}")
			
			self.db_set("status", new_status)
			if new_status == TenderStatus.AWARDED:
				self.db_set("project_status", TenderStatus.AWARDED)

			if new_status == TenderStatus.REJECTED:
				self.db_set("project_status", TenderStatus.REJECTED)
			self.reload()
			
			frappe.msgprint(f"Tender status updated to {new_status}")
			return True
			
		except Exception as e:
			frappe.log_error(
				message=f"Error updating tender status: {str(e)}",
				title="Tender Status Update Failed"
			)
			frappe.throw(f"Error updating status: {str(e)}")

	@frappe.whitelist()
	def create_journal_entry(self) -> Optional[str]:
		"""Create Journal Entry for Bid Bond"""
		try:
			self._validate_journal_entry_requirements()
			self._validate_account_company()
			
			bank_account = self._get_bank_account()
			journal_entry = self._create_bid_bond_journal_entry(bank_account)
			
			journal_entry.insert()
			journal_entry.submit()
			
			# Update tender status and flags
			self.db_set("status", TenderStatus.BID_SUBMITTED)
			self.db_set("has_security_bond_entry", 1)
			
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace, 
				title="Tender: Journal Entry Creation Failed"
			)
			frappe.throw(f"Error creating Journal Entry: {str(e)}")

	def _create_bid_bond_journal_entry(self, bank_account: str):
		"""Create the journal entry document for bid bond"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = self.issuing_date
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Bid Bond for Tender {self.name} - {self.type}"

		# Debit account entry
		journal_entry.append("accounts", {
			"account": self.account,
			"debit_in_account_currency": self.amount,
			"debit": self.amount,
			"party_type": "Customer",
			"party": self.customer_name,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Bid Bond deposit for Tender {self.name}"
		})

		# Credit account entry
		journal_entry.append("accounts", {
			"account": bank_account,
			"credit_in_account_currency": self.amount,
			"credit": self.amount,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Cash payment for Bid Bond Tender {self.name}"
		})

		return journal_entry

	@frappe.whitelist()
	def create_security_refund_entry(self, posting_date=None) -> Optional[str]:
		"""Create Security Refund Entry for Bid Bond Refund"""
		try:
			# Find original journal entry
			original_je_name = self._find_original_journal_entry()
			if not original_je_name:
				frappe.throw("No original Journal Entry found for this Tender")

			# Check if refund already exists
			self._check_existing_refund_entry()

			# Create refund entry
			original_je = frappe.get_doc("Journal Entry", original_je_name)
			refund_entry = self._create_refund_journal_entry(original_je, posting_date)
			
			refund_entry.insert()
			refund_entry.submit()

			self.db_set("status", TenderStatus.SECURITY_RETURNED)

			frappe.msgprint(f"Security Refund Entry {refund_entry.name} created and submitted successfully")
			return refund_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace, 
				title="Tender: Security Refund Entry Failed"
			)
			frappe.throw(f"Error creating Security Refund Entry: {str(e)}")

	def _find_original_journal_entry(self) -> Optional[str]:
		"""Find the original journal entry for this tender"""
		result = frappe.db.sql("""
			SELECT je.name 
			FROM `tabJournal Entry` je
			INNER JOIN `tabJournal Entry Account` jea ON je.name = jea.parent
			WHERE jea.user_remark LIKE %s
			AND je.docstatus = 1
			AND jea.debit > 0
			LIMIT 1
		""", (f"%Bid Bond deposit for Tender {self.name}%",))
		
		return result[0][0] if result else None

	def _check_existing_refund_entry(self):
		"""Check if a refund entry already exists"""
		existing_refund = frappe.db.sql("""
			SELECT je.name 
			FROM `tabJournal Entry` je
			INNER JOIN `tabJournal Entry Account` jea ON je.name = jea.parent
			WHERE jea.user_remark LIKE %s
			AND je.docstatus = 1
			LIMIT 1
		""", (f"%Security refund for Tender {self.name}%",))

		if existing_refund:
			frappe.throw(f"Security Refund Entry {existing_refund[0][0]} already exists for this Tender")

	def _create_refund_journal_entry(self, original_je, posting_date=None):
		"""Create refund journal entry by reversing original entry"""
		refund_entry = frappe.new_doc("Journal Entry")
		refund_entry.company = self.company
		refund_entry.posting_date = posting_date or nowdate()
		refund_entry.voucher_type = "Journal Entry"
		refund_entry.user_remark = f"Security Refund for Tender {self.name} - {self.status}"

		for account_entry in original_je.accounts:
			if account_entry.user_remark and self.name in account_entry.user_remark:
				account_type = frappe.db.get_value("Account", account_entry.account, "account_type")

				# Reverse the debit/credit amounts
				entry_data = {
					"account": account_entry.account,
					"debit_in_account_currency": account_entry.credit_in_account_currency or 0,
					"debit": account_entry.credit or 0,
					"credit_in_account_currency": account_entry.debit_in_account_currency or 0,
					"credit": account_entry.debit or 0,
					"reference_type": self.doctype,
					"reference_name": self.name,
					"user_remark": f"Security refund for Tender {self.name}"
				}

				# Add party information for non-bank accounts
				if account_type != "Bank":
					entry_data.update({
						"party_type": "Customer",
						"party": self.customer_name
					})

				refund_entry.append("accounts", entry_data)

		return refund_entry


	@frappe.whitelist()
	def create_security_bond_entry(self) -> bool:
		"""Update status to indicate security bond request initiated"""
		try:
			self.db_set("status", TenderStatus.REQUEST_INITIATED_FOR_SECURITY_BOND)
			self.reload()
			frappe.msgprint("Status updated to 'Request Initiated For Security Bond'")
			return True
		except Exception as e:
			frappe.log_error(
				message=f"Error creating security bond entry: {str(e)}",
				title="Tender: Security Bond Entry Failed"
			)
			frappe.throw(f"Error creating security bond entry: {str(e)}")

	

	def _validate_required_fields_for_update(self):
		"""Validate required fields before updating details"""
		required_fields = ["amount", "type", "issuing_date", "expiry_date", "bank", "reference_number"]
		missing = [f for f in required_fields if not self.get(f)]
		if missing:
			frappe.throw(f"Please fill all required fields before updating: {', '.join(missing)}")

	@frappe.whitelist()
	def mark_performance_bond(self) -> bool:
		"""Mark tender as having a performance bond"""
		try:
			self.db_set("performance_bond", 1)
			frappe.msgprint("Performance bond marked successfully")
			return True
		except Exception as e:
			frappe.log_error(
				message=f"Error marking performance bond: {str(e)}",
				title="Tender: Performance Bond Marking Failed"
			)
			frappe.throw(f"Error marking performance bond: {str(e)}")

	@frappe.whitelist()
	def convert_security_to_performance_bond(self) -> bool:
		"""Convert security to performance bond"""
		try:
			self.db_set("converted_to_performance", 1)
			frappe.msgprint("Converted to Performance Bond successfully")
			return True
		except Exception as e:
			frappe.log_error(
				message=f"Error converting to performance bond: {str(e)}",
				title="Tender: Convert to Performance Bond Failed"
			)
			frappe.throw(f"Error converting to performance bond: {str(e)}")



# Email and notification integration
def send_security_bond_expiry_alerts(doc, method):
	"""Send email alerts for tenders with security bonds expiring within 30 days"""
	try:
		if doc.status == TenderStatus.BID_SUBMITTED and doc.expiry_date:
			from datetime import datetime, timedelta

			expiry_threshold = datetime.now().date() + timedelta(days=30)
			if doc.expiry_date <= expiry_threshold:
				subject = "Bid Security Expiry Alert"
				message = f"""
				Dear User,<br><br>
				The bid security for Tender <b>{doc.name}</b> is set to expire on <b>{doc.expiry_date}</b>.<br>
				Please take the necessary actions.<br><br>
				Best Regards,<br>
				Inara ERP Team
				"""
				recipients = [user.email for user in frappe.get_all("User", filters={"enabled": 1}, fields=["email"])]
				
				for recipient in recipients:
					frappe.sendmail(
						recipients=recipient,
						subject=subject,
						message=message,
						reference_doctype=doc.doctype,
						reference_name=doc.name
					)
				frappe.msgprint(f"Security bond expiry alerts sent to {len(recipients)} users.")
	except Exception as e:
		frappe.log_error(
			message=f"Error sending security bond expiry alerts: {str(e)}",
			title="Security Bond Expiry Alert Failed"
		)