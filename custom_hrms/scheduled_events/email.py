import frappe
from datetime import datetime
import calendar

def send_email():
    today = datetime.today()
    start_date = today.replace(day=25)
    next_month = (today.month % 12) + 1
    year = today.year + (1 if next_month == 1 and today.month == 12 else 0)
    last_day_next_month = calendar.monthrange(year, next_month)[1]
    end_date = datetime(year, next_month, last_day_next_month)

    # Fetch Bid Securities
    bid_securities = frappe.get_all(
        "Bid Security",
        filters={
            "docstatus": 1,
            "expiry_date": ["between", [start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")]]
        },
        fields=[
            "customer",
            "project",
            "name",
            "amount",
            "type",
            "bank",
            "issuing_date",
            "expiry_date",
            "security_reference_number"
        ]
    )

    # Fetch Performance Securities
    performance_security = frappe.get_all(
        "Performance Security",
        filters={
            "docstatus": 1,
            "expiry_date": ["between", [start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")]]
        },
        fields=[
            "customer",
            "project",
            "name",
            "amount",
            "type",
            "bank",
            "issuing_date",
            "expiry_date",
            "security_reference_number"
        ]
    )
    

    # Build message
    message = f"""
    <body style="font-family: Arial, sans-serif; color: #333; background-color: #f4f6f9; padding: 20px;">
        <div style="max-width: 950px; margin: auto; background: #fff; padding: 25px; border-radius: 10px; 
            box-shadow: 0 2px 8px rgba(0,0,0,0.15); border: 1px solid #e0e0e0;">
    """

    # Table 1: Bid Securities
    if bid_securities:
        message += """
            <h2 style="text-align: center; color: #2c3e50; margin-bottom: 25px; 
                border-bottom: 2px solid #2c3e50; padding-bottom: 10px;">
                Bid Securities Expiring Soon
            </h2>
            <table style="border-collapse: collapse; width: 100%; font-size: 14px; 
                border: 1px solid #ccc; border-radius: 6px; overflow: hidden; margin-bottom: 30px;">
                <thead>
                    <tr style="background-color: #2c3e50; color: #fff; text-align: left;">
                        <th style='padding: 12px; border: 1px solid #ccc;'>Customer</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Project</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Amount</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Type</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Bank</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Issuing Date</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Expiry Date</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Ref #</th>
                    </tr>
                </thead>
                <tbody>
        """
        for i, bs in enumerate(bid_securities):
            row_color = "#fdfdfd" if i % 2 == 0 else "#f7f9fc"
            message += f"""
                <tr style="background-color: {row_color};">
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['customer']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['project']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['amount']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['type']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['bank']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['issuing_date']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['expiry_date']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{bs['security_reference_number']}</td>
                </tr>
            """
        message += """
                </tbody>
            </table>
        """

    # Table 2: Performance Securities
    if performance_security:
        message += """
            <h2 style="text-align: center; color: #2c3e50; margin-bottom: 25px; 
                border-bottom: 2px solid #2c3e50; padding-bottom: 10px;">
                Performance Securities Expiring Soon
            </h2>
            <table style="border-collapse: collapse; width: 100%; font-size: 14px; 
                border: 1px solid #ccc; border-radius: 6px; overflow: hidden;">
                <thead>
                    <tr style="background-color: #2c3e50; color: #fff; text-align: left;">
                        <th style='padding: 12px; border: 1px solid #ccc;'>Customer</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Project</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Amount</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Type</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Bank</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Issuing Date</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Expiry Date</th>
                        <th style='padding: 12px; border: 1px solid #ccc;'>Ref #</th>
                    </tr>
                </thead>
                <tbody>
        """
        for i, ps in enumerate(performance_security):
            row_color = "#fdfdfd" if i % 2 == 0 else "#f7f9fc"
            message += f"""
                <tr style="background-color: {row_color};">
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['customer']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['project']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['amount']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['type']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['bank']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['issuing_date']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['expiry_date']}</td>
                    <td style='padding: 10px; border: 1px solid #ddd;'>{ps['security_reference_number']}</td>
                </tr>
            """
        message += """
                </tbody>
            </table>
        """

    # Closing Note
    message += """
            <p style="margin-top: 25px; font-size: 13px; color: #555; text-align: center; 
                border-top: 1px solid #ddd; padding-top: 15px;">
                🔔 This is an automated notification from Inara ERPNext. Please review expiring securities in time.
            </p>
        </div>
    </body>
    """

    # Send email
    frappe.sendmail(
        recipients=["shehroz.riaz@inara.pk"],
        subject="Securities Expiring Soon",
        message=message,
        delayed=False
    )
