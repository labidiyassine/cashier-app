import base64
import mimetypes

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


def print_sale_receipt(business_id, sale_id, sale_data):
    settings = app_settings.get_settings(business_id)
    logo_uri = _to_data_uri(settings.get("logo_path"))
    business_name = app_settings.get_business_name(business_id) or APP_NAME

    items_html = []
    for item in sale_data["items"]:
        items_html.append(
            f"<tr><td>{item['name']}</td><td style='text-align:right;'>{item['quantity']}</td>"
            f"<td style='text-align:right;'>{item['subtotal']:.3f} {CURRENCY}</td></tr>"
        )

    html = [
        "<html><body style='font-family:Arial; font-size:10pt; color:#222;'>",
    ]
    if logo_uri:
        html.append(
            "<div style='text-align:center; margin-bottom:8px;'>"
            f"<img src='{logo_uri}' style='max-width:120px; max-height:80px;'/>"
            "</div>"
        )
    html.append(
        f"<div style='text-align:center; font-size:14pt; font-weight:bold;'>{business_name}</div>"
        f"<div style='text-align:center; margin-bottom:10px;'>Receipt #{sale_id}</div>"
        "<hr/>"
    )
    html.append(
        "<table width='100%' cellspacing='0' cellpadding='4'>"
        "<tr><th align='left'>Item</th><th align='right'>Qty</th><th align='right'>Total</th></tr>"
        + "".join(items_html)
        + "</table><hr/>"
    )
    html.append(
        f"<div>Subtotal: {sum(item['subtotal'] for item in sale_data['items']):.3f} {CURRENCY}</div>"
        f"<div>Tax: {sale_data.get('tax', 0):.3f} {CURRENCY}</div>"
        f"<div><b>Total: {sale_data['total']:.3f} {CURRENCY}</b></div>"
    )
    if sale_data.get("payment_method") == "cash":
        html.append(
            f"<div>Cash: {sale_data.get('cash_given', 0):.3f} {CURRENCY}</div>"
            f"<div>Change: {sale_data.get('change_due', 0):.3f} {CURRENCY}</div>"
        )
    html.append(
        f"<hr/><div style='text-align:center;'>{RECEIPT_FOOTER}</div>"
        "</body></html>"
    )

    doc = QTextDocument()
    doc.setHtml("".join(html))

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    doc.print(printer)
