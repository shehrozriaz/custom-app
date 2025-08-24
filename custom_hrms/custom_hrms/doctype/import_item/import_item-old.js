frappe.ui.form.on("Import Item", {
    download: function(frm) {
        if (!frm.doc.name) {
            frappe.msgprint("Please save the document first before downloading preview data.", "Document Not Saved", "orange");
            return;
        }
        
        frappe.call({
            method: "custom_hrms.custom_hrms.doctype.import_item.import_item.download_preview_data",
            args: {
                import_item_name: frm.doc.name
            },
            callback: function(r) {
                if (r.message && r.message.csv_content && r.message.filename) {
                    const blob = new Blob([r.message.csv_content], { type: 'text/csv;charset=utf-8;' });

                    const link = document.createElement("a");
                    const url = URL.createObjectURL(blob);
                    link.setAttribute("href", url);
                    link.setAttribute("download", r.message.filename);
                    link.style.visibility = 'hidden';
                    
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    
                    frappe.show_alert({
                        message: `CSV file "${r.message.filename}" downloaded successfully!`,
                        indicator: "green"
                    });
                } else {
                    frappe.msgprint("No data received for download.", "Download Error", "red");
                }
            },
            error: function(err) {
                frappe.msgprint("Error downloading CSV file. Please try again.", "Error", "red");
                console.error("Download error:", err);
            }
        });
    },

    async after_save(frm) {
        if (frm.doc.docstatus === 1) {
            return;
        }
        
        if (!frm.doc.attach_file) return;

        try {
            const fileUrl = frm.doc.attach_file;
            const text = await (await fetch(fileUrl)).text();

            frappe.call({
                method: "custom_hrms.custom_hrms.doctype.import_item.import_item.process_csv",
                args: {
                    file_text: text,
                    file_name: (fileUrl || "").split("/").pop(),
                    import_doc_name: frm.doc.name
                },
                callback: function (r) {
                    if (r.message) {
                        const { preview_html, data } = r.message;

                        if (preview_html) {
                            frm.fields_dict.file_preview.$wrapper.html(preview_html);
                        } else if (data) {
                            frm.fields_dict.file_preview.$wrapper.html(generatePreviewFromJSON(data));
                        } else {
                            frm.fields_dict.file_preview.$wrapper.html("<span>No preview returned.</span>");
                        }

                        setTimeout(() => {
                            display_import_statistics(frm);
                        }, 500);

                        if (data && data.rows && data.rows.length > 0) {
                            let hasInvalid = data.rows.some(row => row.status === "invalid");

                            if (hasInvalid) {
                                frm.page.set_primary_action("Resubmit", () => {
                                    frappe.confirm(
                                        "Some rows are invalid! Do you want to clear all form data and try again?",
                                        function () {
                                            frm.set_value("attach_file", "");

                                            frm.fields_dict.file_preview.$wrapper.html("");

                                            if (frm.fields_dict.items) {
                                                frm.clear_table("items");
                                            }

                                            const fields_to_clear = ["item_name", "description", "uom", "hw_sw_svc"]; // <-- Add your fieldnames here
                                            fields_to_clear.forEach(field => {
                                                if (frm.fields_dict[field]) {
                                                    frm.set_value(field, "");
                                                }
                                            });

                                            frm.refresh();
                                        },
                                    );
                                });
                            } else {
                                frm.page.set_primary_action("Submit", async () => {
                                    frappe.show_alert({
                                        message: "Processing items...",
                                        indicator: "blue"
                                    });
                                    
                                    try {
                                        const fileUrl = frm.doc.attach_file;
                                        const text = await (await fetch(fileUrl)).text();
                                        frappe.call({
                                            method: "custom_hrms.custom_hrms.doctype.import_item.import_item.submit_items_from_csv",
                                            args: {
                                                file_text: text,
                                                file_name: (fileUrl || "").split("/").pop(),
                                                import_doc_name: frm.doc.name
                                            },
                                            callback: function(r) {
                                                if (r.message) {
                                                    const { status, log } = r.message;
                                                    if (frm.fields_dict.log_preview) {
                                                        frm.fields_dict.log_preview.$wrapper.html(log || "");
                                                    }
                                                    if (status === "success") {
                                                        frappe.msgprint({
                                                            title: "Success",
                                                            message: "All items inserted successfully. Document has been submitted.",
                                                            indicator: "green"
                                                        });
                                                        frm.reload_doc();
                                                        setTimeout(() => {
                                                            display_import_statistics(frm);
                                                        }, 1000);
                                                    } else {
                                                        frappe.msgprint({
                                                            title: "Error",
                                                            message: log || "Error occurred during submission.",
                                                            indicator: "red"
                                                        });
                                                    }
                                                }
                                            },
                                            error: function(err) {
                                                if (frm.fields_dict.log_preview) {
                                                    frm.fields_dict.log_preview.$wrapper.html("<span style='color:red;'>Could not insert items.</span>");
                                                }
                                                frappe.msgprint({
                                                    title: "Error",
                                                    message: "Could not insert items. Please try again.",
                                                    indicator: "red"
                                                });
                                            }
                                        });
                                    } catch (error) {
                                        frappe.msgprint({
                                            title: "Error",
                                            message: "Failed to process file. Please check the file format.",
                                            indicator: "red"
                                        });
                                    }
                                });
                            }
                        }
                    }
                },
                error: function (err) {
                    console.error("CSV processing failed:", err);
                    frm.fields_dict.file_preview.$wrapper.html("<span style='color:red;'>Could not process file on server.</span>");
                }
            });
        } catch (err) {
            console.error("Error fetching or processing file:", err);
            frm.fields_dict.file_preview.$wrapper.html("<span style='color:red;'>Could not load file contents.</span>");
        }
    },

    refresh(frm) {
        if (frm.doc.docstatus === 1) {
            frm.page.clear_primary_action();
            frm.page.set_indicator("Submitted", "green");
            frm.set_df_property("download", "hidden", false);
        } else {
            frm.set_df_property("download", "hidden", true);
        }
        frm.page.clear_secondary_action();

        setTimeout(() => {
            $('[data-label="Cancel"]').hide();
            $('.btn-default:contains("Cancel")').hide();
        }, 100);
        if (frm.doc.name && frm.doc.name !== "New Import Item 1") {
            display_import_statistics(frm);
        }
    }
});



function generatePreviewFromJSON(data) {
    let html = "<table style='width:100%;border-collapse:collapse;'><tr><th>Item Code</th>";
    data.headers.forEach(h => html += `<th>${h}</th>`);
    html += "<th>Item Group</th><th>Maintain Stock</th></tr>";

    data.rows.forEach(row => {
        let rowStyle = "";
        if (row.status === "duplicate") rowStyle = "background:#ff6b6b;";
        else if (row.status === "existing") rowStyle = "background:#fff3cd;";
        else if (row.status === "valid") rowStyle = "background:#d4edda;";
        else rowStyle = "background:#fff3cd;";
        html += `<tr style='${rowStyle}'>`;
        html += `<td style='border:1px solid #ccc;padding:4px 8px;'>${row.assigned_item_code || ""}</td>`;
        row.cells.forEach(cell => {
            let style = "border:1px solid #ccc;padding:4px 8px;";
            if (cell.invalid) style += "background:#ffdddd;";
            html += `<td style='${style}'>${cell.value || ""}${cell.note ? " ("+cell.note+")":""}</td>`;
        });
        html += `<td style='border:1px solid #ccc;padding:4px 8px;'>${row.item_group_display || ""}</td>`;
        html += `<td style='border:1px solid #ccc;padding:4px 8px;'>${row.maintain_stock || ""}</td>`;
        html += "</tr>";
    });

    html += "</table>";
    return html;
}

function display_import_statistics(frm) {
    if (!frm.fields_dict.import_history) return;

    if (frm.doc.status && frm.doc.total_rows) {
        let statusColor = "";
        if (frm.doc.status === "Success") statusColor = "color:var(--green);font-weight:bold;";
        else if (frm.doc.status === "Failed") statusColor = "color:var(--red);font-weight:bold;";
        else if (frm.doc.status === "Partial Success") statusColor = "color:var(--orange);font-weight:bold;";
        else if (frm.doc.status === "Pending") statusColor = "color:var(--blue);font-weight:bold;";

        let html = `
            <div class="mt-3">
                <h5 class="mb-2">Import Statistics</h5>
                <div class="table-responsive">
                    <table class="table table-bordered table-sm">
                        <thead class="thead-light">
                            <tr>
                                <th>Status</th>
                                <th>Total Rows</th>
                                <th>Valid</th>
                                <th>Invalid</th>
                                <th>Duplicate</th>
                                <th>Existing</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td style="${statusColor}">${frm.doc.status}</td>
                                <td class="text-center">${frm.doc.total_rows || 0}</td>
                                <td class="text-center text-success">${frm.doc.valid_rows || 0}</td>
                                <td class="text-center text-danger">${frm.doc.invalid_rows || 0}</td>
                                <td class="text-center text-warning">${frm.doc.duplicate_rows || 0}</td>
                                <td class="text-center text-info">${frm.doc.existing_rows || 0}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
        frm.fields_dict.import_history.$wrapper.html(html);
    } else {
        frm.fields_dict.import_history.$wrapper.html(
            `<p class="text-muted font-italic">No import statistics available. Upload and process a CSV file to see statistics.</p>`
        );
    }
}
