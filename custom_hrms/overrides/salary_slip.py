import frappe
from frappe.utils import cstr, flt
from frappe import _
from hrms.hr.utils import calculate_tax_with_marginal_relief


# def custom_calculate_tax_by_tax_slab(annual_taxable_earning, tax_slab, eval_globals=None, eval_locals=None):
#     """Custom implementation of calculate_tax_by_tax_slab function"""
#     from hrms.payroll.doctype.salary_slip.salary_slip import eval_tax_slab_condition
    
#     print(f"=== CUSTOM FUNCTION CALLED ===")
#     print(f"Annual taxable earning: {annual_taxable_earning}")
    
#     tax_amount = 0
#     total_other_taxes_and_charges = 0

#     if annual_taxable_earning > tax_slab.tax_relief_limit:
#         eval_locals.update({"annual_taxable_earning": annual_taxable_earning})

#         for slab in tax_slab.slabs:
#             cond = cstr(slab.condition).strip()
#             if cond and not eval_tax_slab_condition(cond, eval_globals, eval_locals):
#                 continue

#             fixed = slab.custom_fixed_amount or 0
#             percent = slab.percent_deduction or 0

#             # Case 1: No upper limit (i.e., last slab)
#             if not slab.to_amount and annual_taxable_earning >= slab.from_amount:
#                 variable_amount = (annual_taxable_earning - slab.from_amount)
#                 tax = fixed + (variable_amount * percent * 0.01)
#                 tax_amount += tax
#                 print(f"[Slab: {slab.name}] No upper limit | Fixed: {fixed} | Variable on {variable_amount} @ {percent}% = {tax}")
#                 continue

#             # Case 2: Earning within this slab
#             if annual_taxable_earning >= slab.from_amount and annual_taxable_earning < slab.to_amount:
#                 variable_amount = (annual_taxable_earning - slab.from_amount)
#                 tax = fixed + (variable_amount * percent * 0.01)
#                 tax_amount += tax
#                 print(f"[Slab: {slab.name}] Mid slab | Fixed: {fixed} | Variable on {variable_amount} @ {percent}% = {tax}")
#                 break  # stop after matching the correct slab

#             # Case 3: Earning exceeds this slab
#             elif annual_taxable_earning >= slab.from_amount and annual_taxable_earning >= slab.to_amount:
#                 variable_amount = (slab.to_amount - slab.from_amount)
#                 tax = fixed + (variable_amount * percent * 0.01)
#                 tax_amount += tax
#                 print(f"[Slab: {slab.name}] Full slab | Fixed: {fixed} | Variable on {variable_amount} @ {percent}% = {tax}")


#         # Add debugging for marginal relief calculation
#         print(f"Before marginal relief - Tax amount: {tax_amount}")
#         tax_with_marginal_relief = calculate_tax_with_marginal_relief(
#             tax_slab, tax_amount, annual_taxable_earning
#         )
#         if tax_with_marginal_relief is not None:
#             print(f"After marginal relief - Tax amount: {tax_with_marginal_relief}")
#             tax_amount = tax_with_marginal_relief

#         # Add debugging for other taxes and charges
#         print(f"Processing other taxes and charges...")
#         for d in tax_slab.other_taxes_and_charges:
#             if flt(d.min_taxable_income) and flt(d.min_taxable_income) > annual_taxable_earning:
#                 print(f"Skipping charge - Min taxable income {d.min_taxable_income} > {annual_taxable_earning}")
#                 continue

#             if flt(d.max_taxable_income) and flt(d.max_taxable_income) < annual_taxable_earning:
#                 print(f"Skipping charge - Max taxable income {d.max_taxable_income} < {annual_taxable_earning}")
#                 continue
#             other_taxes_and_charges = tax_amount * flt(d.percent) / 100
#             print(f"Adding other charge: {other_taxes_and_charges} (Tax: {tax_amount} * {d.percent}%)")
#             tax_amount += other_taxes_and_charges
#             total_other_taxes_and_charges += other_taxes_and_charges

#     print(f"Final tax calculation - Tax: {tax_amount}, Other charges: {total_other_taxes_and_charges}")
#     print(f"=== CUSTOM FUNCTION END ===")
#     return tax_amount, total_other_taxes_and_charges




def custom_calculate_tax_by_tax_slab(annual_taxable_earning, tax_slab, eval_globals=None, eval_locals=None):
	from hrms.hr.utils import calculate_tax_with_marginal_relief


	tax_amount = 0
	total_other_taxes_and_charges = 0

	if annual_taxable_earning > tax_slab.tax_relief_limit:
		eval_locals.update({"annual_taxable_earning": annual_taxable_earning})

		for slab in tax_slab.slabs:
			cond = cstr(slab.condition).strip()
			if cond and not eval_tax_slab_condition(cond, eval_globals, eval_locals):
				
				continue
			if not slab.to_amount and annual_taxable_earning >= slab.from_amount:
				tax_amount += (annual_taxable_earning - slab.from_amount + 1) * slab.percent_deduction * 0.01
				
				continue

			if annual_taxable_earning >= slab.from_amount and annual_taxable_earning < slab.to_amount:
				tax_amount += (annual_taxable_earning - slab.from_amount + 1) * slab.percent_deduction * 0.01
				
			elif annual_taxable_earning >= slab.from_amount and annual_taxable_earning >= slab.to_amount:
				tax_amount += (slab.to_amount - slab.from_amount + 1) * slab.percent_deduction * 0.01
				

		tax_with_marginal_relief = calculate_tax_with_marginal_relief(
			tax_slab, tax_amount, annual_taxable_earning
		)
		if tax_with_marginal_relief is not None:
			tax_amount = tax_with_marginal_relief

		for d in tax_slab.other_taxes_and_charges:
			if flt(d.min_taxable_income) and flt(d.min_taxable_income) > annual_taxable_earning:
				continue

			if flt(d.max_taxable_income) and flt(d.max_taxable_income) < annual_taxable_earning:
				continue
			other_taxes_and_charges = tax_amount * flt(d.percent) / 100
			tax_amount += other_taxes_and_charges
			total_other_taxes_and_charges += other_taxes_and_charges

	return tax_amount, total_other_taxes_and_charges

# def apply_override():
#     """Apply the function override"""
#     try:
#         import hrms.payroll.doctype.salary_slip.salary_slip as salary_slip_module
        
#         # Store reference to original function
#         original_function = getattr(salary_slip_module, 'calculate_tax_by_tax_slab', None)
        
#         if original_function:
#             # print(f"Original function found: {original_function}")
#             # Replace with custom function
#             salary_slip_module.calculate_tax_by_tax_slab = custom_calculate_tax_by_tax_slab
#             # print("✓ Function override applied: calculate_tax_by_tax_slab")
            
#             # Verify the override
#             new_function = getattr(salary_slip_module, 'calculate_tax_by_tax_slab', None)
#             # print(f"New function: {new_function}")
#             # print(f"Is custom function: {'custom_hrms' in str(new_function)}")
#         else:
#             # print("✗ Original function not found")
            
#     except Exception as e:
#         print(f"✗ Error applying override: {str(e)}")
#         import traceback
#         traceback.print_exc()