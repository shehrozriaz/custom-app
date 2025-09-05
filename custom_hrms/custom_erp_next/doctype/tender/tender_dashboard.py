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
