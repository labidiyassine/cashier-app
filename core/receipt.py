import base64
import mimetypes
import os

from PyQt6.QtGui import QTextDocument
from PyQt6.QtPrintSupport import QPrinter

from config.settings import APP_NAME, CURRENCY, RECEIPT_FOOTER
from core import app_settings
from core.images import resolve_image_path


def _to_data_uri(image_path):
    full_path = resolve_image_path(image_path)
    if not full_path:
        return ""

    mime_type, _ = mimetypes.guess_type(full_path)
    mime_type = mime_type or "image/png"
    with open(full_path, "rb") as file_handle:
        encoded = base64.b64encode(file_handle.read()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def build_sale_receipt_html(business_id, sale_id, sale_data):
    settings = app_settings.get_settings(business_id)
    logo_uri = _to_data_uri(settings.get("logo_path"))
    business_name = app_settings.get_company_name(business_id) or APP_NAME
    fiscal_id = app_settings.get_fiscal_id(business_id)
    sale_date = sale_data.get("created_at")
    sale_date_text = sale_date.strftime("%Y-%m-%d %H:%M") if hasattr(sale_date, "strftime") else str(sale_date or "")
    subtotal = sum(item["subtotal"] for item in sale_data["items"])
    tax = float(sale_data.get("tax", 0) or 0)
    tax_rate_text = f"{(tax / subtotal * 100):.2f}%" if subtotal else "0.00%"

    items_html = []
    for idx, item in enumerate(sale_data["items"], start=1):
        items_html.append(
            f"<tr>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #D6DFE8;'>{idx}</td>"
            f"<td style='padding:8px 10px;border-bottom:1px solid #D6DFE8;'>{item['name']}</td>"
            f"<td style='text-align:center;padding:8px 10px;border-bottom:1px solid #D6DFE8;'>{item['quantity']}</td>"
            f"<td style='text-align:right;padding:8px 10px;border-bottom:1px solid #D6DFE8;'>{item['unit_price']:.3f} {CURRENCY}</td>"
            f"<td style='text-align:right;padding:8px 10px;border-bottom:1px solid #D6DFE8;'>{item['subtotal']:.3f} {CURRENCY}</td>"
            f"</tr>"
        )

    html = [
        "<html><body style='font-family:Arial, sans-serif; font-size:10pt; color:#1F2937; margin:0; padding:0;'>",
        "<div style='background:#1E6F93;color:#fff;padding:22px 26px 18px 26px;'>",
        "<table width='100%' cellspacing='0' cellpadding='0'><tr>",
        "<td style='vertical-align:middle;'>",
        "<div style='font-size:34pt; font-weight:700; letter-spacing:1px; line-height:1;'>INVOICE</div>",
        "</td>",
        "<td style='text-align:right; vertical-align:top;'>",
    ]
    if logo_uri:
        html.append(
            f"<div style='margin-bottom:6px;'><img src='{logo_uri}' style='max-width:90px; max-height:50px; object-fit:contain;'/></div>"
        )
    html.extend([
        f"<div style='font-size:14pt; font-weight:700;'>{business_name}</div>",
        f"<div style='font-size:9pt; opacity:0.95;'>Matricule fiscale: {fiscal_id or '--'}</div>",
        f"<div style='font-size:9pt; opacity:0.95;'>Invoice No.: {sale_id}</div>",
        f"<div style='font-size:9pt; opacity:0.95;'>Date: {sale_date_text}</div>",
        "</td>",
        "</tr></table>",
        "</div>",
        "<div style='padding:18px 26px 12px 26px;'>",
        "<table width='100%' cellspacing='0' cellpadding='0'><tr>",
        "<td style='vertical-align:top;'>",
        "<div style='font-size:10pt; font-weight:700; margin-bottom:6px;'>Bill To</div>",
        f"<div style='font-size:10pt; line-height:1.5;'>{sale_data.get('customer_name') or 'Client'}</div>",
        "</td>",
        "<td style='text-align:right; vertical-align:top;'>",
        f"<div style='font-size:10pt; font-weight:700; margin-bottom:6px;'>Invoice Details</div>",
        f"<div style='font-size:10pt; line-height:1.5;'>Bill No. {sale_id}<br/>Date of Issue {sale_date_text}<br/>Due Date {sale_date_text}</div>",
        "</td>",
        "</tr></table>",
        "</div>",
        "<div style='padding:0 26px;'>",
        "<table width='100%' cellspacing='0' cellpadding='0' style='border-collapse:collapse;'>",
        "<tr style='background:#EAF2F7;color:#1F2937;'>",
        "<th align='left' style='padding:10px 10px;border-bottom:1px solid #B6CAD7;'>Item</th>",
        "<th align='left' style='padding:10px 10px;border-bottom:1px solid #B6CAD7;'>Description</th>",
        "<th align='center' style='padding:10px 10px;border-bottom:1px solid #B6CAD7;'>Hours</th>",
        "<th align='right' style='padding:10px 10px;border-bottom:1px solid #B6CAD7;'>Rate</th>",
        "<th align='right' style='padding:10px 10px;border-bottom:1px solid #B6CAD7;'>Amount</th>",
        "</tr>",
        "".join(items_html),
        "</table>",
        "</div>",
        "<div style='padding:18px 26px 0 26px;'>",
        "<table width='100%' cellspacing='0' cellpadding='0'><tr>",
        "<td style='width:55%; vertical-align:top;'>",
        "<div style='font-size:10pt; font-weight:700; margin-bottom:8px;'>Terms</div>",
        "<div style='font-size:9pt; color:#4B5563;'>Thank you for your business!</div>",
        "</td>",
        "<td style='width:45%;'>",
        "<table width='100%' cellspacing='0' cellpadding='4' style='border-collapse:collapse;'>",
        f"<tr><td align='right'><b>Subtotal</b></td><td align='right' style='width:120px;'>{subtotal:.3f} {CURRENCY}</td></tr>",
        f"<tr><td align='right'><b>Discount</b></td><td align='right'>{sale_data.get('discount', 0):.3f} {CURRENCY}</td></tr>",
        f"<tr><td align='right'><b>Tax Rate</b></td><td align='right'>{tax_rate_text}</td></tr>",
        f"<tr><td align='right'><b>Tax</b></td><td align='right'>{tax:.3f} {CURRENCY}</td></tr>",
        "<tr><td colspan='2' style='padding-top:6px;'><div style='border-top:1px solid #9FB6C5;'></div></td></tr>",
        f"<tr><td align='right' style='font-size:12pt; font-weight:700;'>Total</td><td align='right' style='font-size:12pt; font-weight:700; color:#1E6F93;'>{sale_data['total']:.3f} {CURRENCY}</td></tr>",
        "</table>",
        "</td>",
        "</tr>",
        "</table>",
        "</div>",
        f"<div style='margin-top:22px;background:#1E6F93;color:#fff;text-align:center;padding:12px 16px;font-weight:700;'>{RECEIPT_FOOTER}</div>",
        "</body></html>",
    ])
    return "".join(html)


def save_sale_pdf(business_id, sale_id, sale_data, file_path):
    html = build_sale_receipt_html(business_id, sale_id, sale_data)

    doc = QTextDocument()
    doc.setHtml(html)

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(os.path.abspath(file_path))
    doc.print(printer)


def print_sale_receipt(business_id, sale_id, sale_data):
    doc = QTextDocument()
    doc.setHtml(build_sale_receipt_html(business_id, sale_id, sale_data))

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    doc.print(printer)
