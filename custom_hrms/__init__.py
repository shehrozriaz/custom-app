__version__ = '0.0.1'

# def apply_overrides():
#     """Apply function overrides when app is imported"""
#     try:
#         from .overrides.salary_slip import apply_override
#         apply_override()
#     except Exception as e:
#         print(f"Failed to apply overrides in __init__: {str(e)}")

# # Apply overrides immediately when module is imported
# apply_overrides()


from .overrides import income_tax_override
