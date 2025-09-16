frappe.ui.form.on("Import Item", {
    refresh: function (frm) {
        if (!frm.doc.name || frm.doc.__islocal) {
            frm.fields_dict.preview.$wrapper.html(
                "<p style='color:gray;'>Save the document first to load preview data.</p>"
            );
            return;
        }
        setup_download_button(frm);
        load_preview_table(frm);
    },
});

function setup_download_button(frm) {
    if (frm.fields_dict.download?.$input) {
        frm.fields_dict.download.$input.off("click").on("click", function () {
            if (frm.doc.preview_data) {
                try {
                    const data = JSON.parse(frm.doc.preview_data);
                    generate_and_download_csv(data);
                } catch (e) {
                    console.error("Error parsing preview_data:", e);
                    frappe.msgprint({
                        title: __("Error"),
                        message: __("Unable to parse preview data."),
                        indicator: "red",
                    });
                }
            } else {
                frappe.msgprint({
                    title: __("No Data Found"),
                    message: __("Preview data is empty or not available."),
                    indicator: "orange",
                });
            }
        });
    }
}

function generate_and_download_csv(data) {

    const firstHeader = ["Bulk Edit Items"];
    const secondHeader = [
        "SKU", "Item Code", "Item Name", "Item Description", "Qty", "UOM",
        "Item Group", "GST %", "Unit Price"
    ];
    const thirdHeader = [
        "customer_item_code", "item_code", "item_name", "description", "qty", "uom",
        "item_group", "item_tax_template", "rate"
    ];

    let csvContent = firstHeader.join(",") + "\n";
    csvContent += secondHeader.join(",") + "\n";
    csvContent += thirdHeader.join(",") + "\n";
        csvContent += "\n";
        csvContent += "The CSV format is case sensitive\n";
        csvContent += "Do not edit preset headers\n";
        csvContent += "------\n";

    if (Array.isArray(data) && data.length > 0) {
        data.forEach((row) => {
            const values = secondHeader.map((header) => {
                let value = row[header] || "";
                if (header === "GST %" && typeof value === "string" && value.trim() !== "") {
                    value = value.replace(/\s+%$/, "%");
                    value = `GST I-${value} - IT`;
                }
                return `"${value}"`;
            });
            csvContent += values.join(",") + "\n";
        });
    }

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "import_items.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}


function load_preview_table(frm) {
    frappe.call({
        method: "custom_hrms.custom_hrms.doctype.import_item.import_item.get_preview_data",
        args: { docname: frm.doc.name },
        callback: function (r) {
            if (!r.message || !r.message.success) {
                frm.fields_dict.preview.$wrapper.html(
                    "<p style='color:red;'>No preview data available.</p>"
                );
                frm.clear_custom_buttons();
                return;
            }

            const required_headers = [
                "S.No. ",
                "HW/SW/SVC",
                "Item Code",
                "Item Name",
                "Item Description",
                "Qty",
                "UOM",
                "Currency",
                "GST %",
                "Item Group",
                "Maintain Stock"
            ];

            let html = `
                <div style="max-height:350px; overflow:auto; border:1px solid #e0e0e0; border-radius:6px;">
                    <table class="table table-bordered table-striped" style="font-size:13px; margin:0;">
                        <thead>
                            <tr>
            `;

            required_headers.forEach((h) => {
                html += `<th style="background:#f8f8f8; font-weight:bold;">${frappe.utils.escape_html(h)}</th>`;
            });
            html += `</tr></thead><tbody>`;

            r.message.data.forEach((row) => {
                let rowStyle = row["Valid Row"] === 0 ? "background-color:#fff3cd;" : "";

                html += `<tr style="${rowStyle}">`;

                required_headers.forEach((h) => {
                    let cellStyle = "";

                    if (h === "UOM" && (row["UOM Exists"] === 0 || row["Valid UOM"] === 0)) {
                        cellStyle = "color:#fff; background-color:#dc3545; font-weight:bold;";
                    }
                    if (h === "HW/SW/SVC" && row["HW/SW/SVC Exists"] === 0) {
                        cellStyle = "color:#fff; background-color:#dc3545; font-weight:bold;";
                    }
                    if (h === "Item Name" && row["Item Name Exists"] === 0) {
                        cellStyle = "color:#fff; background-color:#dc3545; font-weight:bold;";
                    }
                    if (h === "Item Description" && row["Item Description Exists"] === 0) {
                        cellStyle = "color:#fff; background-color:#dc3545; font-weight:bold;";
                    }

                    html += `<td style="${cellStyle}">${frappe.utils.escape_html(row[h] || "")}</td>`;
                });

                html += `</tr>`;
            });

            html += `</tbody></table></div>`;

            frm.fields_dict.preview.$wrapper.html(html);

            frm.clear_custom_buttons();
            if (r.message.has_invalid) {
                frm.disable_save();
                frappe.show_alert({
                    message: "Some rows are invalid. Please fix before submitting.",
                    indicator: "red",
                });

                frm.add_custom_button("Resubmit", function () {
                    frappe.confirm("Are you sure you want to resubmit?", function () {
                        frm.set_value("attach_file", "");
                        frm.fields_dict.preview.$wrapper.html(
                            "<p style='color:gray;'>Please re-upload a CSV file.</p>"
                        );
                        frm.enable_save();
                        frm.clear_custom_buttons();
                        frappe.msgprint("You can now attach a new CSV and submit again.");
                    });
                }).addClass("btn-primary");
            } else {
                frm.enable_save();
            }
        },
    });
}