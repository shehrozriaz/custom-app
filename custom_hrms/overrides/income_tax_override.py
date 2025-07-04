import frappe
from hrms.payroll.report.income_tax_computation.income_tax_computation import IncomeTaxComputationReport
from frappe.utils import add_days, flt, getdate, rounded
from hrms.payroll.doctype.salary_slip.salary_slip import SalarySlip
from erpnext.accounts.utils import get_fiscal_year


def custom_get_total_taxable_amount(self):

	print("\n\nCustom get_total_taxable_amount called")

	self.add_column("Total Taxable Amount")

	for employee, emp_details in self.employees.items():
		total_taxable_amount = 0.0
		annual_taxable_amount = tax_exemption_declaration = standard_tax_exemption_amount = 0.0

		last_ss = self.get_last_salary_slip(employee)

		if last_ss and last_ss.end_date == self.payroll_period_end_date:
			annual_taxable_amount, tax_exemption_declaration, standard_tax_exemption_amount = (
				frappe.db.get_value(
					"Salary Slip",
					last_ss.name,
					[
						"annual_taxable_amount",
						"tax_exemption_declaration",
						"standard_tax_exemption_amount",
					],
				)
			)
		else:
			future_salary_slips = self.future_salary_slips.get(employee, [])
			if future_salary_slips:
				last_ss = future_salary_slips[0]
				annual_taxable_amount = last_ss.get("annual_taxable_amount", 0.0)
				tax_exemption_declaration = last_ss.get("tax_exemption_declaration", 0.0)
				standard_tax_exemption_amount = last_ss.get("standard_tax_exemption_amount", 0.0)

		# Get current fiscal year
		fiscal_year = frappe.db.get_value(
			"Fiscal Year",
			{
				"year_start_date": ["<=", self.payroll_period_start_date],
				"year_end_date": [">=", self.payroll_period_end_date],
			},
			"name",
		)
		if not fiscal_year:
			# Fallback to user default if not found
			fiscal_year = frappe.defaults.get_user_default("fiscal_year")
		emp_details["fiscal_year"] = fiscal_year

		# Get Employee Expense Claims (in this period, status = Paid)
		expense_claims = frappe.get_all(
			"Expense Claim",
			filters={
				"employee": employee,
				"docstatus": 1,
				"status": "Paid",
				"posting_date": ["between", [self.payroll_period_start_date, self.payroll_period_end_date]],
			},
			fields=["name"],
		)

		total_medical_amount = 0.0
		for claim in expense_claims:
			medical_details = frappe.get_all(
				"Expense Claim Detail",
				filters={
					"parent": claim["name"],
					"expense_type": "Medical"
				},
				fields=["amount"]
			)
			for detail in medical_details:
				total_medical_amount += detail["amount"]


		if annual_taxable_amount:
			# Remove exemptions already factored into salary slip so that report can apply its own logic (declaration vs proof)
			total_taxable_amount = (
				flt(annual_taxable_amount)
				+ flt(tax_exemption_declaration)
				+ flt(standard_tax_exemption_amount)
				- emp_details["total_exemption"]
				+ total_medical_amount
			)

		emp_details["total_taxable_amount"] = total_taxable_amount



def custom_compute_taxable_earnings_for_year(self):

    print("\n\nCustom compute_taxable_earnings_for_year called")
    # Fetch expense claims for the employee that are "Paid" and within the same fiscal year as the salary slip
    fiscal_year = get_fiscal_year(date=self.start_date, company=self.company, as_dict=1)

    expense_claims = frappe.get_all(
        "Expense Claim",
        filters={
            "employee": self.employee,
            "docstatus": 1,
            "status": "Paid",
            "posting_date": [">=", fiscal_year.year_start_date],
            "posting_date": ["<=", fiscal_year.year_end_date],
        },
        fields=["name", "posting_date", "total_claimed_amount", "status"],
    )

    total_medical_amount = 0.0

    for claim in expense_claims:
        expense_details = frappe.get_all(
            "Expense Claim Detail",
            filters={"parent": claim["name"]},
            fields=["expense_type", "amount"]
        )
        claim["expense_details"] = expense_details

        for detail in expense_details:
            if detail["expense_type"] == "Medical":
                total_medical_amount += detail["amount"]


    # get taxable_earnings, opening_taxable_earning, paid_taxes for previous period
    self.previous_taxable_earnings, exempted_amount = self.get_taxable_earnings_for_prev_period(
        self.payroll_period.start_date, self.start_date, self.tax_slab.allow_tax_exemption
    )

    self.previous_taxable_earnings_before_exemption = self.previous_taxable_earnings + exempted_amount

    self.compute_current_and_future_taxable_earnings()

    # Deduct taxes forcefully for unsubmitted tax exemption proof and unclaimed benefits in the last period
    if self.payroll_period.end_date <= getdate(self.end_date):
        self.deduct_tax_for_unsubmitted_tax_exemption_proof = 1
        self.deduct_tax_for_unclaimed_employee_benefits = 1

    # Get taxable unclaimed benefits
    self.unclaimed_taxable_benefits = 0
    if self.deduct_tax_for_unclaimed_employee_benefits:
        self.unclaimed_taxable_benefits = self.calculate_unclaimed_taxable_benefits()

    # Total exemption amount based on tax exemption declaration
    self.total_exemption_amount = self.get_total_exemption_amount()

    # Employee Other Incomes
    self.other_incomes = self.get_income_form_other_sources() or 0.0

    # Total taxable earnings including additional and other incomes
    self.total_taxable_earnings = (
        self.previous_taxable_earnings
        + self.current_structured_taxable_earnings
        + self.future_structured_taxable_earnings
        + self.current_additional_earnings
        + self.other_incomes
        + self.unclaimed_taxable_benefits
        - self.total_exemption_amount
        + total_medical_amount
        
    )




    # Total taxable earnings without additional earnings with full tax
    self.total_taxable_earnings_without_full_tax_addl_components = (
        self.total_taxable_earnings - self.current_additional_earnings_with_full_tax
    )



IncomeTaxComputationReport.get_total_taxable_amount = custom_get_total_taxable_amount
SalarySlip.compute_taxable_earnings_for_year = custom_compute_taxable_earnings_for_year
