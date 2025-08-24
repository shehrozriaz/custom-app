# Copyright (c) 2025
# License information in license.txt

import csv
import io
import frappe
import json
from frappe.model.document import Document, _
from frappe.utils.file_manager import get_file_path
from typing import List, Dict, Any

HW_SW_SVC_VALUES = {"HW", "SW", "SVC"}

ITEM_GROUP_MAP = {
    "HW": "Products",
    "SW": "Products",
    "SVC": "Services"
}

MAINTAIN_STOCK_MAP = {
    "HW": 1,
    "SW": 1,
    "SVC": 0
}


class ImportItem(Document):
    def validate(self):
        self._validate_csv_attachment()
        self._load_reference_data()
        json_data = self._parse_and_enrich_csv()
        frappe.response["preview_data"] = json_data
        has_invalid = any(row.get("Valid Row") == 0 for row in json_data)
        frappe.response["action_items"] = {"submit_btn": not has_invalid}

        

    def before_submit(self):
        try:
            self._load_reference_data()
            json_data = self._parse_and_enrich_csv()
            has_invalid = any(row.get("Valid Row") == 0 for row in json_data)
            if has_invalid:
                frappe.throw(
                    _("You cannot submit this document because some rows in the CSV are invalid. "
                    "Please fix the errors and try again.")
                )

            self.preview_data = json.dumps(json_data, indent=4)

            for row in json_data:
                if row.get("Existing") == 0:
                    item_doc = frappe.get_doc({
                        "doctype": "Item",
                        "item_code": row.get("Item Code"),
                        "item_name": row.get("Item Name"),
                        "description": row.get("Item Description"),
                        "item_group": row.get("Item Group"),
                        "is_stock_item": row.get("Maintain Stock") or 0,
                        "stock_uom": row.get("UOM")
                    })
                    item_doc.insert(ignore_permissions=True)

            frappe.db.commit()

        except Exception as e:
            frappe.db.rollback()
            frappe.throw(_("An error occurred while saving preview data or inserting items: {0}").format(str(e)))

    def _validate_csv_attachment(self):
        """Ensure a valid CSV file is attached"""
        if not self.attach_file:
            frappe.throw("Please attach a CSV file before saving.")
        if not self.attach_file.lower().endswith('.csv'):
            frappe.throw("Please upload a valid CSV file.")

    def _parse_and_enrich_csv(self):
        """Read, parse and enrich CSV data"""
        file_doc = frappe.get_doc("File", {"file_url": self.attach_file})
        file_path = get_file_path(file_doc.file_name)

        try:
            with open(file_path, "r", encoding="utf-8") as csv_file:
                raw_content = csv_file.read()
        except Exception:
            frappe.throw("Unable to read the attached CSV file.")

        sio = io.StringIO(raw_content)
        reader = csv.DictReader(sio)
        rows = [row for row in reader if any(row.values())]

        if not rows:
            return []

        self._enrich_rows(rows)
        return rows

    def _load_reference_data(self):
        """Load reusable data sets once for efficiency"""
        self.valid_hw_sw_svc = HW_SW_SVC_VALUES
        self.item_group_map = ITEM_GROUP_MAP
        self.maintain_stock_map = MAINTAIN_STOCK_MAP
        self.valid_uoms = set(self._get_valid_uoms())
        self.existing_items = self._get_existing_items()
        self.existing_lookup = {
            (item["item_name"].strip(), item["description"].strip()): item["item_code"]
            for item in self.existing_items
        }
        self.last_item_number = self._get_last_item_number()

    def _enrich_rows(self, rows: List[Dict[str, Any]]):
        next_num = self.last_item_number + 1

        csv_item_names = {r.get("Item Name", "").strip() for r in rows}
        csv_item_descs = {r.get("Item Description", "").strip() for r in rows}
        csv_uoms = {r.get("UOM", "").strip() for r in rows}
        csv_hw_sw_svc = {r.get("HW/SW/SVC", "").strip() for r in rows}

        for idx, row in enumerate(rows, start=1):
            hw_sw_svc = (row.get("HW/SW/SVC") or "").strip()
            item_name = (row.get("Item Name") or "").strip()
            item_desc = (row.get("Item Description") or "").strip()
            uom = (row.get("UOM") or "").strip()

            row["HW/SW/SVC Exists"] = int(hw_sw_svc in csv_hw_sw_svc)
            row["Item Name Exists"] = int(item_name in csv_item_names)
            row["Item Description Exists"] = int(item_desc in csv_item_descs)
            row["UOM Exists"] = int(uom in csv_uoms)

            row["Valid UOM"] = int(uom in self.valid_uoms)
            row["Item Group"] = self.item_group_map.get(hw_sw_svc, "")
            row["Maintain Stock"] = self.maintain_stock_map.get(hw_sw_svc, "")

            key = (item_name, item_desc)
            if key in self.existing_lookup:
                row["Existing"] = 1
                row["Item Code"] = self.existing_lookup[key]
            else:
                row["Existing"] = 0
                row["Item Code"] = f"IT-{str(next_num).zfill(7)}"
                next_num += 1

            row["Valid Row"] = self._is_row_valid(
                hw_sw_svc=hw_sw_svc,
                item_name=item_name,
                item_desc=item_desc,
                uom=uom
            )

    def _is_row_valid(self, hw_sw_svc: str, item_name: str, item_desc: str, uom: str) -> int:
        if not hw_sw_svc or hw_sw_svc not in self.valid_hw_sw_svc:
            return 0
        if not item_name:
            return 0
        if not item_desc:
            return 0
        if not uom or uom not in self.valid_uoms:
            return 0
        return 1

    @staticmethod
    def _get_existing_items():
        return frappe.get_all(
            "Item",
            fields=["item_code", "item_name", "description"]
        )

    @staticmethod
    def _get_last_item_number():
        last_code = frappe.db.get_value("Item", {}, "item_code", order_by="creation desc")
        if last_code and last_code.startswith("IT-"):
            try:
                return int(last_code.split("-")[1])
            except ValueError:
                return 0
        return 0

    @staticmethod
    def _get_valid_uoms():
        return [uom.name for uom in frappe.get_all("UOM")]

@frappe.whitelist()
def get_preview_data(docname: str):
    """Fetch enriched CSV data for the given document"""
    try:
        doc = frappe.get_doc("Import Item", docname)
        
        doc._load_reference_data()
        json_data = doc._parse_and_enrich_csv()

        response = {
            "success": True,
            "data": json_data,
            "has_invalid": any(row.get("Valid Row") == 0 for row in json_data)
        }

        if doc.docstatus == 1 and hasattr(doc, "preview_data") and doc.preview_data:
            try:
                response["downloadable_data"] = json.loads(doc.preview_data)
            except Exception:
                response["downloadable_data"] = []

        return response

    except Exception as e:
        frappe.log_error(f"Failed to fetch preview data: {e}", "Import Item Preview")
        return {
            "success": False,
            "message": str(e),
            "data": []
        }
