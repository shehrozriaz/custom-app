# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

import frappe
import traceback
from frappe.model.document import Document
from frappe.utils import nowdate
from typing import TYPE_CHECKING, Optional, List, Dict, Any

if TYPE_CHECKING:
	from frappe.types import DF


class PerformanceBondStatus:
	"""Constants for performance bond status values"""
	PERFORMANCE_BOND_INITIATED = "Performance Bond Initiated"
	PERFORMANCE_BOND_SUBMITTED = "Performance Bond Submitted"
	REQUESTED_SECURITY_BOND_RETURN = "Requested Security Bond Return"
	SECURITY_BOND_RETURNED = "Security Bond Returned"
	REQUESTED_PERFORMANCE_BOND_RETURN = "Requested Performance Bond Return"
	PERFORMANCE_BOND_RETURNED = "Performance Bond Returned"
	CONVERTED_TO_PERFORMANCE = "Converted to Performance"

	@classmethod
	def get_valid_statuses(cls) -> List[str]:
		"""Get list of all valid status values"""
		return [
			cls.PERFORMANCE_BOND_INITIATED,
			cls.PERFORMANCE_BOND_SUBMITTED,
			cls.REQUESTED_SECURITY_BOND_RETURN,
			cls.SECURITY_BOND_RETURNED,
			cls.REQUESTED_PERFORMANCE_BOND_RETURN,
			cls.PERFORMANCE_BOND_RETURNED,
			cls.CONVERTED_TO_PERFORMANCE,
		]


class PerformanceBond(Document):
	if TYPE_CHECKING:
		from_opportunity: DF.Link
		from_bid_security: DF.Link
		customer_name: DF.Link
		company: DF.Link
		currency: DF.Link
		amount: DF.Currency
		type: DF.Literal["", "Pay Order", "Bank Guarantee", "Cash Deposit"]
		issuing_date: DF.Date
		issuing_bank: DF.Link
		reference_number: DF.Data
		account: DF.Link
		has_bid_security: DF.Check
		status: DF.Literal[
			"",
			"Performance Bond Initiated",
			"Performance Bond Submitted",
			"Requested Security Bond Return",
			"Security Bond Returned",
			"Requested Performance Bond Return",
			"Performance Bond Returned",
			"Converted to Performance",
		]
		project: DF.Link
		attachment: DF.Attach
		remarks: DF.SmallText
		is_converted_from_security: DF.Check

	def validate(self):
		"""Validate document before saving"""
		self._validate_required_fields()
		self._validate_amount()

	def _validate_required_fields(self):
		"""Validate required fields"""
		required_fields = ["from_opportunity", "from_bid_security", "company", "currency"]
		for field in required_fields:
			if not self.get(field):
				frappe.throw(f"{frappe.get_meta(self.doctype).get_label(field)} is required")

	def _validate_amount(self):
		"""Validate amount is positive"""
		if self.amount and self.amount <= 0:
			frappe.throw("Amount must be greater than zero")

	def before_submit(self):
		"""Validate before submission"""
		self._validate_submission_requirements()

	def _validate_submission_requirements(self):
		"""Validate fields required for submission"""
		if not self.customer_name:
			frappe.throw("Customer Name is required for submission")

	def on_update_after_submit(self):
		"""Handle updates after document is submitted"""
		if self.docstatus == 1:
			performance_security_log = self.append("performance_security_log_table", {
						"customer_name": self.customer_name,
						"amount": self.amount,
						"type": self.type,
						"issuing_date": self.issuing_date,
						"expiry_date": self.expiry_date,
						"bank": self.issuing_bank,
						"reference_number": self.reference_number
					})
			performance_security_log.db_insert()

	def on_submit(self):
		"""Handle document submission with rollback on error"""
		try:
			performance_security_log = self.append("performance_security_log_table", {
				"customer_name": self.customer_name,
				"amount": self.amount,
				"type": self.type,
				"issuing_date": self.issuing_date,
				"expiry_date": self.expiry_date,
				"bank": self.issuing_bank,
				"reference_number": self.reference_number
			})
			performance_security_log.db_insert()

			if getattr(self, "from_bid_security", None):
				converted = frappe.db.get_value("Tender", self.from_bid_security, "converted_to_performance")
				if converted == 0:
					missing_fields = []
					for field in ["amount", "type", "issuing_date", "expiry_date", "issuing_bank", "reference_number"]:
						if not self.get(field):
							label = frappe.get_meta(self.doctype).get_label(field)
							missing_fields.append(label)
					if missing_fields:
						frappe.throw(f"Required Fields are: {', '.join(missing_fields)}")

				if converted:
					self.db_set("status", PerformanceBondStatus.CONVERTED_TO_PERFORMANCE)
					frappe.db.set_value("Tender", self.from_bid_security, "performance_bond", 1)
					frappe.msgprint("Status set to 'Converted to Performance' and Tender updated")
					self.reload()
					return
			
			self._update_status_on_submit()
			self._update_tender_performance_bond_flag()
			self._update_tender_conversion_flag()
			frappe.msgprint("Document Submitted to Finance Team")
		except Exception as e:
			frappe.db.rollback()
			frappe.log_error(message=traceback.format_exc(), title="PerformanceBond.on_submit Error")
			frappe.throw(f"An error occurred during submission: {str(e)}")

	def _update_status_on_submit(self):
		"""Update status when document is submitted"""
		frappe.db.set_value(
			self.doctype,
			self.name,
			"status",
			PerformanceBondStatus.PERFORMANCE_BOND_INITIATED,
			update_modified=False
		)
		self.reload()

	def _update_tender_performance_bond_flag(self):
		"""Update performance bond flag in related tender"""
		if getattr(self, "from_bid_security", None):
			try:
				frappe.db.set_value("Tender", self.from_bid_security, "performance_bond", 1)
			except Exception as e:
				frappe.log_error(
					f"Failed to update Tender {self.from_bid_security} for performance bond flag: {e}",
					"PerformanceBond.on_submit",
				)

	def _update_tender_conversion_flag(self):
		"""Update conversion flag in related tender if this is a conversion"""
		if getattr(self, "from_bid_security", None) and getattr(self, "is_converted_from_security", None):
			try:
				frappe.db.set_value("Tender", self.from_bid_security, "converted_to_performance", 1)
			except Exception as e:
				frappe.log_error(
					f"Failed to update Tender {self.from_bid_security} for conversion flag: {e}",
					"PerformanceBond._update_tender_conversion_flag",
				)
	
	@frappe.whitelist()
	def create_performance_bond(self, docname: str) -> Optional[str]:
		"""Create Performance Bond Journal Entry"""
		try:
			self._validate_performance_bond_requirements()
			self._validate_account_company()
			
			bank_account = self._get_bank_account()
			journal_entry = self._create_performance_bond_journal_entry(bank_account)
			
			journal_entry.insert()
			journal_entry.submit()
			
			# Update status and tender flags
			self.db_set("status", PerformanceBondStatus.PERFORMANCE_BOND_SUBMITTED)
			self._update_tender_after_journal_entry()
			
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace,
				title="PerformanceBond: Journal Entry Creation Failed"
			)
			frappe.throw(f"An error occurred while creating Performance Bond: {str(e)}")

	def _validate_performance_bond_requirements(self):
		"""Validate required fields for performance bond creation"""
		validations = [
			(self.amount, "Amount is required to create Performance Bond"),
			(self.company, "Company is required to create Performance Bond"),
			(self.account, "Account is required to create Performance Bond"),
			(self.issuing_bank, "Issuing Bank is required to create Performance Bond"),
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
				"name": self.issuing_bank
			}
		)
		return bank_accounts[0]["account"] if bank_accounts else self.issuing_bank

	def _create_performance_bond_journal_entry(self, bank_account: str):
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
			"party": self.customer_name,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Bond deposit for Tender {self.name}"
		})

		# Credit account entry
		journal_entry.append("accounts", {
			"account": bank_account,
			"credit_in_account_currency": self.amount,
			"credit": self.amount,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Cash payment for Performance Bond Tender {self.name}"
		})

		return journal_entry

	def _update_tender_after_journal_entry(self):
		"""Update tender performance bond flag after journal entry creation"""
		if getattr(self, "from_bid_security", None):
			try:
				frappe.db.set_value("Tender", self.from_bid_security, "performance_bond", 1)
			except Exception as e:
				frappe.log_error(
					f"Failed to update Tender {self.from_bid_security} after PB JE creation: {e}",
					"PerformanceBond.create_performance_bond",
				)

	@frappe.whitelist()
	def request_security_bond_return(self) -> bool:
		"""Request security bond return"""
		try:
			self.db_set("status", PerformanceBondStatus.REQUESTED_SECURITY_BOND_RETURN)
			self.reload()
			frappe.msgprint("Requested Security Bond Return")
			return True

		except Exception as e:
			frappe.log_error(
				f"Error requesting security bond return: {str(e)}",
				"PerformanceBond.request_security_bond_return"
			)
			frappe.throw(f"Error requesting security bond return: {str(e)}")

	@frappe.whitelist()
	def record_security_bond_return(self, posting_date: Optional[str] = None) -> Optional[str]:
		"""Record security bond return by creating reversal journal entry"""
		try:
			tender_data = self._get_tender_data()
			self._validate_tender_data(tender_data)
			self._validate_account_company_for_return(tender_data["account"])
			
			bank_account = self._get_bank_account_for_tender(tender_data["bank"])
			journal_entry = self._create_security_bond_return_journal_entry(tender_data, bank_account, posting_date)
			
			journal_entry.insert()
			journal_entry.submit()
			
			self.db_set("status", PerformanceBondStatus.SECURITY_BOND_RETURNED)
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully for Security Bond Return")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace,
				title="PerformanceBond: Security Bond Return Failed"
			)
			frappe.throw(f"Error recording security bond return: {str(e)}")

	def _get_tender_data(self) -> Dict[str, Any]:
		"""Get tender data for security bond return"""
		from_bid_security = self.from_bid_security
		if not from_bid_security:
			frappe.throw("From Bid Security is required for security bond return")

		tender_data = frappe.db.get_value(
			"Tender",
			from_bid_security,
			["bank", "account", "amount"],
			as_dict=True
		)
		
		if not tender_data:
			frappe.throw(f"Tender {from_bid_security} not found")
		
		return tender_data

	def _validate_tender_data(self, tender_data: Dict[str, Any]):
		"""Validate tender data for security bond return"""
		required_fields = ["amount", "account", "bank"]
		missing = [field for field in required_fields if not tender_data.get(field)]
		if missing:
			frappe.throw(f"Missing required tender data: {', '.join(missing)}")

	def _validate_account_company_for_return(self, account: str):
		"""Validate account company for return entry"""
		account_company = frappe.db.get_value("Account", account, "company")
		if account_company != self.company:
			frappe.throw(f"Account {account} does not belong to company {self.company}")

	def _get_bank_account_for_tender(self, bank: str) -> str:
		"""Get bank account for tender"""
		bank_accounts = frappe.get_all(
			"Bank Account",
			fields=["account"],
			filters={
				"is_company_account": 1,
				"name": bank
			}
		)
		return bank_accounts[0]["account"] if bank_accounts else bank

	def _create_security_bond_return_journal_entry(self, tender_data: Dict[str, Any], bank_account: str, posting_date: Optional[str] = None):
		"""Create journal entry for security bond return"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = posting_date or nowdate()
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Security Bond Return for Tender {self.from_bid_security}"

		# Debit bank account
		journal_entry.append("accounts", {
			"account": bank_account,
			"debit_in_account_currency": tender_data["amount"],
			"debit": tender_data["amount"],
			"reference_type": "Tender",
			"reference_name": self.from_bid_security,
			"user_remark": f"Security Bond return for Tender {self.from_bid_security}"
		})

		# Credit customer account
		journal_entry.append("accounts", {
			"account": tender_data["account"],
			"credit_in_account_currency": tender_data["amount"],
			"credit": tender_data["amount"],
			"party_type": "Customer",
			"party": self.customer_name,
			"reference_type": "Tender",
			"reference_name": self.from_bid_security,
			"user_remark": f"Security Bond return reversal for Tender {self.from_bid_security}"
		})

		return journal_entry

	@frappe.whitelist()
	def request_performance_bond_return_entry(self) -> bool:
		"""Request performance bond return entry"""
		try:
			self.db_set("status", PerformanceBondStatus.REQUESTED_PERFORMANCE_BOND_RETURN)
			self.reload()
			frappe.msgprint("Requested Performance Bond Return Entry")
			return True

		except Exception as e:
			frappe.log_error(
				f"Error requesting performance bond return entry: {str(e)}",
				"PerformanceBond.request_performance_bond_return_entry"
			)
			frappe.throw(f"Error requesting performance bond return entry: {str(e)}")

	@frappe.whitelist()
	def record_performance_bond_returned(self, posting_date: Optional[str] = None) -> Optional[str]:
		"""Record performance bond return by creating reversal journal entry, using provided posting_date if given"""
		try:
			entry_date = posting_date or nowdate()
			if getattr(self, "from_bid_security", None):
				converted = frappe.db.get_value("Tender", self.from_bid_security, "converted_to_performance")
				if converted:
					tender_data = self._get_tender_data_for_performance_return()
					self._validate_tender_data_for_performance_return(tender_data)
					self._validate_account_company_for_return(tender_data["account"])
					bank_account = self._get_bank_account_for_tender(tender_data["bank"])
					journal_entry = self._create_performance_bond_return_journal_entry_from_tender(tender_data, bank_account, entry_date)
					journal_entry.insert()
					journal_entry.submit()
					self.db_set("status", PerformanceBondStatus.PERFORMANCE_BOND_RETURNED)
					frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully for Performance Bond Return")
					return journal_entry.name
			self._validate_performance_bond_return_requirements()
			self._validate_account_company()
			bank_account = self._get_bank_account()
			journal_entry = self._create_performance_bond_return_journal_entry(bank_account, entry_date)
			journal_entry.insert()
			journal_entry.submit()
			self.db_set("status", PerformanceBondStatus.PERFORMANCE_BOND_RETURNED)
			frappe.msgprint(f"Journal Entry {journal_entry.name} created and submitted successfully for Performance Bond Return")
			return journal_entry.name

		except Exception as e:
			error_trace = traceback.format_exc()
			frappe.log_error(
				message=error_trace,
				title="PerformanceBond: Performance Bond Return Failed"
			)
			frappe.throw(f"Error recording performance bond return: {str(e)}")

	def _validate_performance_bond_return_requirements(self):
		"""Validate required fields for performance bond return"""
		required_fields = ["amount", "account", "issuing_bank"]
		missing = [field for field in required_fields if not getattr(self, field, None)]
		if missing:
			frappe.throw(f"Missing required fields for Performance Bond return: {', '.join(missing)}")

	def _get_tender_data_for_performance_return(self) -> Dict[str, Any]:
		"""Get tender data for performance bond return"""
		from_bid_security = self.from_bid_security
		if not from_bid_security:
			frappe.throw("From Bid Security is required for performance bond return")

		tender_data = frappe.db.get_value(
			"Tender",
			from_bid_security,
			["bank", "account", "amount", "company", "currency", "customer_name"],
			as_dict=True
		)
		
		if not tender_data:
			frappe.throw(f"Tender {from_bid_security} not found")
		
		return tender_data

	def _validate_tender_data_for_performance_return(self, tender_data: Dict[str, Any]):
		"""Validate tender data for performance bond return"""
		required_fields = ["amount", "account", "bank", "company", "currency", "customer_name"]
		missing = [field for field in required_fields if not tender_data.get(field)]
		if missing:
			frappe.throw(f"Missing required tender data: {', '.join(missing)}")

	def _create_performance_bond_return_journal_entry_from_tender(self, tender_data: Dict[str, Any], bank_account: str, posting_date: Optional[str] = None):
		"""Create journal entry for performance bond return using tender data and custom posting date"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = tender_data["company"]
		journal_entry.posting_date = posting_date or nowdate()
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Performance Bond Return for Tender {self.from_bid_security} - Converted from Security"

		# Debit bank account
		journal_entry.append("accounts", {
			"account": bank_account,
			"debit_in_account_currency": tender_data["amount"],
			"debit": tender_data["amount"],
			"reference_type": self.doctype,  # Reference to Performance Bond
			"reference_name": self.name,     # Reference to Performance Bond
			"user_remark": f"Performance Bond return for Tender {self.from_bid_security}"
		})

		# Credit customer account
		journal_entry.append("accounts", {
			"account": tender_data["account"],
			"credit_in_account_currency": tender_data["amount"],
			"credit": tender_data["amount"],
			"party_type": "Customer",
			"party": tender_data["customer_name"],
			"reference_type": self.doctype,  # Reference to Performance Bond
			"reference_name": self.name,     # Reference to Performance Bond
			"user_remark": f"Performance Bond return reversal for Tender {self.from_bid_security}"
		})

		return journal_entry

	def _create_performance_bond_return_journal_entry(self, bank_account: str, posting_date: Optional[str] = None):
		"""Create journal entry for performance bond return with custom posting date"""
		journal_entry = frappe.new_doc("Journal Entry")
		journal_entry.company = self.company
		journal_entry.posting_date = posting_date or nowdate()
		journal_entry.voucher_type = "Journal Entry"
		journal_entry.user_remark = f"Performance Bond Return for Tender {self.name} - {self.type}"

		# Debit bank account
		journal_entry.append("accounts", {
			"account": bank_account,
			"debit_in_account_currency": self.amount,
			"debit": self.amount,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Bond return for Tender {self.name}"
		})

		# Credit customer account
		journal_entry.append("accounts", {
			"account": self.account,
			"credit_in_account_currency": self.amount,
			"credit": self.amount,
			"party_type": "Customer",
			"party": self.customer_name,
			"reference_type": self.doctype,
			"reference_name": self.name,
			"user_remark": f"Performance Bond return reversal for Tender {self.name}"
		})

		return journal_entry