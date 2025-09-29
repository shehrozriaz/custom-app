# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from typing import TYPE_CHECKING, Optional, List, Dict, Any
import traceback

if TYPE_CHECKING:
	from frappe.types import DF

class BidSecurity(Document):
	"""Constants for tender status values"""
	AWARDED = "Awarded"
	REJECTED = "Rejected"
	BID_ENTRY_RECORDED = "Bid Entry Recorded"
	BID_RETURN_ENTRY_RECORDED = "Bid Return Entry Recorded"
	SECURITY_RETURNED = "Security Returned"
	CONVERTED_TO_PERFORMANCE_BOND = "Converted to Performance Bond"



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
		customer: DF.Link
		company: DF.Link
		amount: DF.Currency
		account: DF.Link
		bank: DF.Link
		type: DF.Literal["", "Pay Order", "Bank Guarantee", "Draft"]
		issuing_date: DF.Date
		security_reference_number: DF.Data
		expiry_date: DF.Date
		bid_declaration: DF.Check

	@classmethod
	def get_valid_statuses(cls) -> List[str]:
		"""Get list of all valid status values"""
		return [
			cls.AWARDED,
			cls.REJECTED,
			cls.SECURITY_RETURNED,
			cls.CONVERTED_TO_PERFORMANCE_BOND,
		]

	def before_submit(self):
		if not self.bid_declaration:
			self._create_bid_security_log_entry()
		# self.reload()


	def on_update_after_submit(self):
		if self.docstatus == 1 and self.bid_declaration and not self.declaration_to_security:
			frappe.db.set_value("Bid Security", self.name, "declaration_to_security", 1)
			
			if self.amount and self.type and self.issuing_date and self.expiry_date and self.bank and self.security_reference_number:
				self._create_bid_security_log_entry()

		self.reload()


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

	
	def _create_bid_bond_journal_entry(self, bank_account: str):
		"""Create the journal entry document for bid bond"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = self.issuing_date
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Bid Security for Tender {self.name} - {self.type}"

		# Debit account entry
		journal_entry.append("accounts", {
			"account": self.account,
			"debit_in_account_currency": self.amount,
			"debit": self.amount,
			"party_type": "Customer",
			"party": self.customer,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Bid Security deposit for Tender {self.name}"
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


	def _create_refund_journal_entry(self, original_je, posting_date=None):
		"""Create refund journal entry by reversing original entry"""
		refund_entry = frappe.new_doc("Journal Entry")
		refund_entry.company = self.company
		refund_entry.posting_date = posting_date
		refund_entry.voucher_type = "Journal Entry"
		refund_entry.user_remark = f"Security Refund for Bid Security {self.name} - {self.status}"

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
					"user_remark": f"Security refund for Bid Security {self.name}"
				}

				# Add party information for non-bank accounts
				if account_type != "Bank":
					entry_data.update({
						"party_type": "Customer",
						"party": self.customer
					})

				refund_entry.append("accounts", entry_data)

		return refund_entry



	@frappe.whitelist()
	def create_security_entry(self) -> Optional[str]:
		"""Create Journal Entry for Bid Bond"""
		try:
			self._validate_journal_entry_requirements()
			self._validate_account_company()
			
			bank_account = self._get_bank_account()
			journal_entry = self._create_bid_bond_journal_entry(bank_account)
			
			journal_entry.insert()
			journal_entry.submit()
			
			self.db_set("state", BidSecurity.BID_ENTRY_RECORDED)
			
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully")
			return journal_entry.name

		except frappe.PermissionError as perm_error:
			frappe.throw(
				f"Permission denied: You don't have sufficient permissions to create Journal Entry" )
		except frappe.ValidationError as val_error:
			frappe.throw(f"Validation Error: {str(val_error)}")
		except Exception as e:
			error_message = str(e)
			
			if any(keyword in error_message.lower() for keyword in ['permission', 'not allowed', 'access denied', 'insufficient']):
				frappe.throw(
					f"Permission Error: You don't have sufficient permissions to create Journal Entry. "
					f"Please contact your system administrator. Error: {error_message}"
				)
			
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace, 
				title="Tender: Journal Entry Creation Failed"
			)
			frappe.throw(f"Error creating Journal Entry: {error_message}")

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
		""", (f"%Bid Security deposit for Tender {self.name}%",))  # <-- updated string to match creation
		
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
		""", (f"%Security refund for Bid Security {self.name}%",))  # <-- updated string

		if existing_refund:
			frappe.throw(f"Security Refund Entry {existing_refund[0][0]} already exists for this Tender")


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

			self.db_set("state", BidSecurity.BID_RETURN_ENTRY_RECORDED)

			frappe.msgprint(f"Security Refund Entry {refund_entry.name} created and submitted successfully")
			return refund_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace, 
				title="Tender: Security Refund Entry Failed"
			)
			frappe.throw(f"Error creating Security Refund Entry: {str(e)}")



	@frappe.whitelist()
	def update_doc_status(self, new_status: str) -> bool:
		"""Update tender status with validation"""
		try:
			if new_status == "Converted from Declaration to Security":
				self.db_set("declaration_to_security", True)
			self.db_set("state", new_status)
			self.reload()
			frappe.msgprint(f"Status updated to {new_status}")
			return True
			
		except Exception as e:
			frappe.log_error(
				message=f"Error updating status: {str(e)}",
				title="Status Update Failed"
			)
			frappe.throw(f"Error updating status: {str(e)}")

	
	def _create_bid_security_log_entry(self):
		"""Create and insert a bid security log entry"""
		bid_security_log = self.append("bid_security_log", {
			"customer_name": self.customer,
			"amount": self.amount,
			"type": self.type,
			"issuing_date": self.issuing_date,
			"expiry_date": self.expiry_date,
			"bank": self.bank,
			"reference_number": self.security_reference_number,
			"bid_security_attachment": self.bid_security_attachment
		})
		bid_security_log.db_insert()
