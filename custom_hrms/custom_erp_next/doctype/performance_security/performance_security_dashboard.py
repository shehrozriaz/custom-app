# Copyright (c) 2025, Inara and contributors
# For license information, please see license.txt

from frappe import _

def get_data():
    return {
        "fieldname": "reference_name",
        "transactions": [
            {
                "label": _("Journal Entries"),
                "items": ["Journal Entry"]
            }
        ]
    }

