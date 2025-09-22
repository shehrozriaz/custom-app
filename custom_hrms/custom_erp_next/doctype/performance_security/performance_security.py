# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
import traceback
from frappe.model.document import Document
from frappe.utils import nowdate
from typing import TYPE_CHECKING, Optional, List, Dict, Any

if TYPE_CHECKING:
	from frappe.types import DF

class PerformanceSecurity(Document):
	"""Constants for performance security status values"""
	PERFORMANCE_SECURITY_SUBMITTED = "Performance Security Submitted"
	REQUESTED_PERFORMANCE_SECURITY_RETURN = "Requested Performance Security Return"
	PERFORMANCE_SECURITY_RETURNED = "Performance Security Returned"

	if TYPE_CHECKING:
		opportunity: DF.Link
		customer: DF.Link
		company: DF.Link
		currency: DF.Link
		amount: DF.Currency
		type: DF.Literal["", "Pay Order", "Bank Guarantee", "Cash Deposit"]
		issuing_date: DF.Date
		expiry_date: DF.Date
		bank: DF.Link
		security_reference_number: DF.Data
		account: DF.Link
		state: DF.Literal[
			"",
			
		]
		project: DF.Link
		attachment: DF.Attach
		remarks: DF.SmallText

	@classmethod
	def get_valid_statuses(cls) -> List[str]:
		"""Get list of all valid status values"""
		return [
			cls.PERFORMANCE_SECURITY_SUBMITTED,
			cls.REQUESTED_PERFORMANCE_SECURITY_RETURN,
			cls.PERFORMANCE_SECURITY_RETURNED,
		]

	def before_submit(self):
		child_table_field = "perormance_security"
		if not hasattr(self, child_table_field):
			return
		performance_security_log = self.append(child_table_field, {
			"customer_name": self.customer,
			"amount": self.amount,
			"type": self.type,
			"issuing_date": self.issuing_date,
			"expiry_date": self.expiry_date,
			"bank": self.bank,
			"reference_number": self.security_reference_number
		})
		performance_security_log.db_insert()
		

	def on_update_after_submit(self):
		child_table_field = "perormance_security"
		if not hasattr(self, child_table_field):
			return
		performance_security_log = self.append(child_table_field, {
			"customer_name": self.customer,
			"amount": self.amount,
			"type": self.type,
			"issuing_date": self.issuing_date,
			"expiry_date": self.expiry_date,
			"bank": self.bank,
			"reference_number": self.security_reference_number
		})
		performance_security_log.db_insert()

	def _validate_performance_bond_requirements(self):
		"""Validate required fields for performance bond creation"""
		validations = [
			(self.amount, "Amount is required to create Performance Bond"),
			(self.company, "Company is required to create Performance Bond"),
			(self.account, "Account is required to create Performance Bond"),
			(self.bank, "Issuing Bank is required to create Performance Bond"),
		]
		
		for field_value, error_message in validations:
			if not field_value:
				frappe.throw(error_message)

	def _validate_account_company(self):
		"""Validate that account belongs to the selected company"""
		account_company = frappe.db.get_value("Account", self.account, "company")
		if account_company != self.company:
			frappe.throw(f"Account {self.account} does not belong to company {self.company}")

	def _get_bank_account(self) -> str:
		"""Get bank account for the selected issuing bank"""
		bank_accounts = frappe.get_all(
			"Bank Account",
			fields=["account"],
			filters={
				"is_company_account": 1,
				"name": self.bank
			}
		)
		return bank_accounts[0]["account"] if bank_accounts else self.bank

	def _create_performance_security_journal_entry(self, bank_account: str):
		"""Create the journal entry document for performance bond"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = self.issuing_date
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Performance Bond for Tender {self.name} - {self.type}"

		# Debit account entry
		journal_entry.append("accounts", {
			"account": self.account,
			"debit_in_account_currency": self.amount,
			"debit": self.amount,
			"party_type": "Customer",
			"party": self.customer,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Security deposit for {self.name}"
		})

		# Credit account entry
		journal_entry.append("accounts", {
			"account": bank_account,
			"credit_in_account_currency": self.amount,
			"credit": self.amount,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Payment for Performance Security {self.name}"
		})

		return journal_entry

	def _create_performance_security_return_journal_entry(self, bank_account: str, posting_date: Optional[str] = None):
		"""Create journal entry for performance Security return with custom posting date"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = posting_date or nowdate()
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Performance Security Return for {self.name} - {self.type}"

		# Debit bank account
		journal_entry.append("accounts", {
			"account": bank_account,
			"debit_in_account_currency": self.amount,
			"debit": self.amount,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Security return for {self.name}"
		})

		# Credit customer account
		journal_entry.append("accounts", {
			"account": self.account,
			"credit_in_account_currency": self.amount,
			"credit": self.amount,
			"party_type": "Customer",
			"party": self.customer,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Security return reversal for {self.name}"
		})

		return journal_entry


	@frappe.whitelist()
	def create_security_entry(self) -> Optional[str]:
		"""Create Performance Bond Journal Entry"""
		try:
			self._validate_performance_bond_requirements()
			self._validate_account_company()
			
			bank_account = self._get_bank_account()
			journal_entry = self._create_performance_security_journal_entry(bank_account)
			
			journal_entry.insert()
			journal_entry.submit()
			
			# Update status and tender flags
			self.db_set("state", PerformanceSecurity.PERFORMANCE_SECURITY_SUBMITTED)
			
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace,
				title="PerformanceBond: Journal Entry Creation Failed"
			)
			frappe.throw(f"An error occurred while creating Performance Bond: {str(e)}")

	@frappe.whitelist()
	def create_security_return_entry(self, posting_date: Optional[str] = None) -> Optional[str]:
		try:
			entry_date = posting_date
			self._validate_account_company()
			bank_account = self._get_bank_account()
			journal_entry = self._create_performance_security_return_journal_entry(bank_account, entry_date)
			journal_entry.insert()
			journal_entry.submit()
			self.db_set("state", PerformanceSecurity.PERFORMANCE_SECURITY_RETURNED)
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully for Performance Security Return")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace,
				title="PerformanceBond: Performance Bond Return Failed"
			)
			frappe.throw(f"Error recording performance bond return: {str(e)}")

	@frappe.whitelist()
	def update_doc_status(self, new_status: str) -> bool:
		"""Update tender status with validation"""
		try:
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
