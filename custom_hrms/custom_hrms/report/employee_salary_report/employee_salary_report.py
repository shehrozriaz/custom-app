# Copyright (c) 2025, Inara Technologies Pvt. Ltd.

import frappe
from frappe import _
from frappe.utils import flt

import erpnext
from hrms.payroll.report.income_tax_computation.income_tax_computation import IncomeTaxComputationReport

salary_slip = frappe.qb.DocType("Salary Slip")
salary_detail = frappe.qb.DocType("Salary Detail")
salary_component = frappe.qb.DocType("Salary Component")

def execute(filters=None):
    if not filters:
        filters = {}

    currency = None
    if filters.get("currency"):
        currency = filters.get("currency")
    company_currency = erpnext.get_company_currency(filters.get("company"))

    salary_slips = get_salary_slips_for_payroll_period(filters, company_currency)
    if not salary_slips:
        return [], []

    earning_types, ded_types = get_earning_and_deduction_types(salary_slips)
    columns = get_columns(earning_types, ded_types)

    ss_earning_map = get_salary_slip_details(salary_slips, currency, company_currency, "earnings")
    ss_ded_map = get_salary_slip_details(salary_slips, currency, company_currency, "deductions")

    doj_map = get_employee_doj_map()

    employee_map = {}
    for ss in salary_slips:
        emp = ss.employee
        if emp not in employee_map:
            employee_map[emp] = {
                "employee": emp,
                "employee_name": ss.employee_name,
                "data_of_joining": doj_map.get(emp),
                "branch": ss.branch,
                "department": ss.department,
                "designation": ss.designation,
                "company": ss.company,
                "total_loan_repayment": 0.0,
            }
            for e in earning_types:
                employee_map[emp][frappe.scrub(e)] = 0.0
            for d in ded_types:
                employee_map[emp][frappe.scrub(d)] = 0.0
            employee_map[emp]["gross_pay"] = 0.0
            employee_map[emp]["total_deduction"] = 0.0
            employee_map[emp]["net_pay"] = 0.0

        # Sum up components
        for e in earning_types:
            employee_map[emp][frappe.scrub(e)] += ss_earning_map.get(ss.name, {}).get(e, 0.0) or 0.0
        for d in ded_types:
            employee_map[emp][frappe.scrub(d)] += ss_ded_map.get(ss.name, {}).get(d, 0.0) or 0.0
        employee_map[emp]["total_loan_repayment"] += ss.total_loan_repayment or 0.0
        if currency == company_currency:
            employee_map[emp]["gross_pay"] += flt(ss.gross_pay) * flt(ss.exchange_rate)
            employee_map[emp]["total_deduction"] += flt(ss.total_deduction) * flt(ss.exchange_rate)
            employee_map[emp]["net_pay"] += flt(ss.net_pay) * flt(ss.exchange_rate)
        else:
            employee_map[emp]["gross_pay"] += flt(ss.gross_pay)
            employee_map[emp]["total_deduction"] += flt(ss.total_deduction)
            employee_map[emp]["net_pay"] += flt(ss.net_pay)

    tax_report = IncomeTaxComputationReport({
        "company": filters.get("company"),
        "payroll_period": filters.get("payroll_period"),
        "employee": None,
        "department": None,
        "employee_status": None,
        "consider_tax_exemption_declaration": 0,
    })
    tax_report.get_data()
    tax_data = tax_report.employees

    for emp, row in employee_map.items():
        tax_row = tax_data.get(emp)
        if tax_row:
            row["total_taxable_amount"] = tax_row.get("total_taxable_amount", 0.0)
            row["total_applicable_tax"] = tax_row.get("applicable_tax", 0.0)
            row["total_tax_deducted"] = tax_row.get("total_tax_deducted", 0.0)
            row["payable_tax"] = tax_row.get("payable_tax", 0.0)

        # Medical Reimbursement
        medical_amount = 0.0
        pp = frappe.db.get_value("Payroll Period", filters.get("payroll_period"), ["start_date", "end_date"], as_dict=True)
        if pp:
            expense_claims = frappe.get_all(
                "Expense Claim",
                filters={
                    "employee": emp,
                    "docstatus": 1,
                    "status": "Paid",
                    "posting_date": ["between", [pp.start_date, pp.end_date]],
                },
                fields=["name"],
            )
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
                    medical_amount += detail["amount"]
        if medical_amount:
            row["medical_reimbursement"] = medical_amount

    data = list(employee_map.values())
    return columns, data

def get_earning_and_deduction_types(salary_slips):
    salary_component_and_type = {_("Earning"): [], _("Deduction"): []}

    for salary_component in get_salary_components(salary_slips):
        component_type = get_salary_component_type(salary_component)
        salary_component_and_type[_(component_type)].append(salary_component)

    return sorted(salary_component_and_type[_("Earning")]), sorted(salary_component_and_type[_("Deduction")])

def update_column_width(ss, columns):
    if ss.branch is not None:
        columns[3].update({"width": 120})
    if ss.department is not None:
        columns[4].update({"width": 120})
    if ss.designation is not None:
        columns[5].update({"width": 120})
    if ss.leave_without_pay is not None:
        columns[9].update({"width": 120})

def get_columns(earning_types, ded_types):
    columns = [
        {
            "label": _("Employee"),
            "fieldname": "employee",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 120,
        },
        {
            "label": _("Employee Name"),
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 140,
        },
        {
            "label": _("Date of Joining"),
            "fieldname": "data_of_joining",
            "fieldtype": "Date",
            "width": 80,
        },
        {
            "label": _("Branch"),
            "fieldname": "branch",
            "fieldtype": "Link",
            "options": "Branch",
            "width": 120,
        },
        {
            "label": _("Department"),
            "fieldname": "department",
            "fieldtype": "Link",
            "options": "Department",
            "width": 120,
        },
        {
            "label": _("Designation"),
            "fieldname": "designation",
            "fieldtype": "Link",
            "options": "Designation",
            "width": 120,
        },
        {
            "label": _("Company"),
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 120,
        },
    ]

    for earning in earning_types:
        columns.append(
            {
                "label": earning,
                "fieldname": frappe.scrub(earning),
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            }
        )

    columns.append(
        {
            "label": _("Gross Pay"),
            "fieldname": "gross_pay",
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        }
    )

    for deduction in ded_types:
        columns.append(
            {
                "label": deduction,
                "fieldname": frappe.scrub(deduction),
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            }
        )

    columns.extend(
        [
            {
                "label": _("Loan Repayment"),
                "fieldname": "total_loan_repayment",
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            },
            {
                "label": _("Total Deduction"),
                "fieldname": "total_deduction",
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            },
            {
                "label": _("Net Pay"),
                "fieldname": "net_pay",
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            },
            {
                "label": _("Medical Reimbursement"),
                "fieldname": "medical_reimbursement",
                "fieldtype": "Currency",
                "options": "currency",
                "width": 120,
            },
            {
                "label": _("Total Taxable Amount"),
                "fieldname": "total_taxable_amount",
                "fieldtype": "Currency",
                "width": 120,
            },
            {
                "label": _("Total Applicable Tax"),
                "fieldname": "total_applicable_tax",
                "fieldtype": "Currency",
                "width": 120,
            },
            {
                "label": _("Total Tax Deducted"),
                "fieldname": "total_tax_deducted",
                "fieldtype": "Currency",
                "width": 120,
            },
            {
                "label": _("Payable Tax"),
                "fieldname": "payable_tax",
                "fieldtype": "Currency",
                "width": 120,
            },
            {
                "label": _("Currency"),
                "fieldtype": "Data",
                "fieldname": "currency",
                "options": "Currency",
                "hidden": 1,
            },
        ]
    )
    return columns

def get_salary_components(salary_slips):
    return (
        frappe.qb.from_(salary_detail)
        .where((salary_detail.amount != 0) & (salary_detail.parent.isin([d.name for d in salary_slips])))
        .select(salary_detail.salary_component)
        .distinct()
    ).run(pluck=True)

def get_salary_component_type(salary_component):
    return frappe.db.get_value("Salary Component", salary_component, "type", cache=True)


def get_salary_slips_for_payroll_period(filters, company_currency):
    query = frappe.qb.from_(salary_slip).select(salary_slip.star)
    query = query.where(salary_slip.docstatus == 1)

    if filters.get("payroll_period"):
        pp = frappe.db.get_value("Payroll Period", filters["payroll_period"], ["start_date", "end_date"], as_dict=True)
        if pp:
            query = query.where((salary_slip.start_date >= pp.start_date) & (salary_slip.end_date <= pp.end_date))

    if filters.get("company"):
        query = query.where(salary_slip.company == filters.get("company"))

    if filters.get("employee"):
        query = query.where(salary_slip.employee == filters.get("employee"))

    if filters.get("currency") and filters.get("currency") != company_currency:
        query = query.where(salary_slip.currency == filters.get("currency"))

    if filters.get("department"):
        query = query.where(salary_slip.department == filters["department"])

    if filters.get("designation"):
        query = query.where(salary_slip.designation == filters["designation"])

    if filters.get("branch"):
        query = query.where(salary_slip.branch == filters["branch"])

    salary_slips = query.run(as_dict=1)
    return salary_slips or []

def get_employee_doj_map():
    employee = frappe.qb.DocType("Employee")

    result = (frappe.qb.from_(employee).select(employee.name, employee.date_of_joining)).run()

    return frappe._dict(result)

def get_salary_slip_details(salary_slips, currency, company_currency, component_type):
    salary_slips = [ss.name for ss in salary_slips]

    result = (
        frappe.qb.from_(salary_slip)
        .join(salary_detail)
        .on(salary_slip.name == salary_detail.parent)
        .where((salary_detail.parent.isin(salary_slips)) & (salary_detail.parentfield == component_type))
        .select(
            salary_detail.parent,
            salary_detail.salary_component,
            salary_detail.amount,
            salary_slip.exchange_rate,
        )
    ).run(as_dict=1)

    ss_map = {}

    for d in result:
        ss_map.setdefault(d.parent, frappe._dict()).setdefault(d.salary_component, 0.0)
        if currency == company_currency:
            ss_map[d.parent][d.salary_component] += flt(d.amount) * flt(
                d.exchange_rate if d.exchange_rate else 1
            )
        else:
            ss_map[d.parent][d.salary_component] += flt(d.amount)

    return ss_map