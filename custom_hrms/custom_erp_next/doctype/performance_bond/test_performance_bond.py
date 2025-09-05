# Copyright (c) 2025, Inara and Contributors
# See license.txt

import frappe
import unittest
from frappe.tests.utils import FrappeTestCase
from frappe.utils import nowdate, add_days


class TestPerformanceBond(FrappeTestCase):
	"""Test cases for Performance Bond"""
	
	def setUp(self):
		"""Set up test data"""
		self.test_customer = self._create_test_customer()
		self.test_company = frappe.get_doc("Company", frappe.defaults.get_global_default("company"))
		
	def _create_test_customer(self):
		"""Create a test customer if it doesn't exist"""
		customer_name = "Test Customer for Performance Bond"
		if not frappe.db.exists("Customer", customer_name):
			customer = frappe.new_doc("Customer")
			customer.customer_name = customer_name
			customer.customer_type = "Company"
			customer.customer_group = "Commercial"
			customer.territory = "All Territories"
			customer.insert(ignore_permissions=True)
			return customer
		return frappe.get_doc("Customer", customer_name)
	
	def test_performance_bond_creation(self):
		"""Test creating a performance bond document"""
		pb = frappe.new_doc("Performance Bond")
		pb.from_opportunity = "Test Opportunity"
		pb.from_bid_security = "Test Tender"
		pb.customer_name = self.test_customer.name
		pb.company = self.test_company.name
		pb.currency = "USD"
		pb.amount = 10000
		pb.type = "Bank Guarantee"
		pb.validity = add_days(nowdate(), 30)
		
		# Test validation
		try:
			pb.validate()
		except Exception as e:
			self.fail(f"Validation failed: {str(e)}")
	
	def test_amount_validation(self):
		"""Test amount validation"""
		pb = frappe.new_doc("Performance Bond")
		pb.amount = -1000
		
		with self.assertRaises(frappe.ValidationError):
			pb._validate_amount()
	
	def test_validity_date_validation(self):
		"""Test validity date validation"""
		pb = frappe.new_doc("Performance Bond")
		pb.validity = add_days(nowdate(), -1)  # Past date
		
		with self.assertRaises(frappe.ValidationError):
			pb._validate_validity_date()
	
	def test_status_constants(self):
		"""Test status constants are properly defined"""
		from custom_hrms.custom_erp_next.doctype.performance_bond.performance_bond import PerformanceBondStatus
		
		expected_statuses = [
			"Performance Bond Initiated",
			"Performance Bond Submitted",
			"Requested Security Bond Return",
			"Security Bond Returned",
			"Requested Performance Bond Return",
			"Performance Bond Returned"
		]
		
		actual_statuses = PerformanceBondStatus.get_valid_statuses()
		self.assertEqual(set(expected_statuses), set(actual_statuses))
	
	def tearDown(self):
		"""Clean up test data"""
		# Clean up any test documents created
		pass


def create_test_performance_bond():
	"""Helper function to create a test performance bond"""
	pb = frappe.new_doc("Performance Bond")
	pb.from_opportunity = "Test Opportunity"
	pb.from_bid_security = "Test Tender"
	pb.customer_name = "Test Customer"
	pb.company = frappe.defaults.get_global_default("company")
	pb.currency = "USD"
	pb.amount = 10000
	pb.type = "Bank Guarantee"
	pb.validity = add_days(nowdate(), 30)
	return pb
