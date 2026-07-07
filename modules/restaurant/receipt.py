import base64
import mimetypes
from datetime import datetime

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
    with open(full_path, "rb") as fh:
        encoded = base64.b64encode(fh.read()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def print_table_bill(business_id, table, order_id, items, subtotal, tax, total):
    """Print a pre-payment bill/check for a restaurant table."""
    settings      = app_settings.get_settings(business_id)
    logo_uri      = _to_data_uri(settings.get("logo_path"))
    business_name = app_settings.get_business_name(business_id) or APP_NAME
    now           = datetime.now().strftime("%Y-%m-%d %H:%M")

    rows_html = "".join(
        f"<tr>"
        f"<td style='padding:4px 6px;'>{i['name']}</td>"
        f"<td style='text-align:right;padding:4px 6px;'>{float(i['quantity']):.0f}</td>"
        f"<td style='text-align:right;padding:4px 6px;'>{float(i['unit_price']):.3f}</td>"
        f"<td style='text-align:right;padding:4px 6px;'>{float(i['subtotal']):.3f} {CURRENCY}</td>"
        f"</tr>"
        for i in items
    )

    zone_line = f" — {table['zone']}" if table.get("zone") else ""

    html = ["<html><body style='font-family:Arial;font-size:10pt;color:#222;'>"]

    if logo_uri:
        html.append(
            "<div style='text-align:center;margin-bottom:8px;'>"
            f"<img src='{logo_uri}' style='max-width:120px;max-height:80px;'/>"
            "</div>"
        )

    html.append(
        f"<div style='text-align:center;font-size:14pt;font-weight:bold;'>{business_name}</div>"
        f"<div style='text-align:center;margin-bottom:4px;font-size:11pt;'>"
        f"Table: <b>{table['name']}{zone_line}</b></div>"
        f"<div style='text-align:center;color:#888;font-size:9pt;margin-bottom:10px;'>"
        f"Order #{order_id} &nbsp;·&nbsp; {now}</div>"
        "<hr/>"
    )

    html.append(
        "<table width='100%' cellspacing='0' cellpadding='0'>"
        "<tr style='border-bottom:1px solid #ddd;'>"
        "<th align='left' style='padding:4px 6px;'>Item</th>"
        "<th align='right' style='padding:4px 6px;'>Qty</th>"
        "<th align='right' style='padding:4px 6px;'>Price</th>"
        "<th align='right' style='padding:4px 6px;'>Total</th>"
        "</tr>"
        + rows_html
        + "</table><hr/>"
    )

    html.append(
        f"<table width='100%' cellspacing='0' cellpadding='2'>"
        f"<tr><td>Subtotal</td><td align='right'>{subtotal:.3f} {CURRENCY}</td></tr>"
        f"<tr><td>Tax</td><td align='right'>{tax:.3f} {CURRENCY}</td></tr>"
        f"<tr><td><b>Total</b></td><td align='right'><b>{total:.3f} {CURRENCY}</b></td></tr>"
        f"</table>"
        f"<hr/>"
        f"<div style='text-align:center;color:#888;font-size:9pt;'>{RECEIPT_FOOTER}</div>"
        "</body></html>"
    )

    doc = QTextDocument()
    doc.setHtml("".join(html))
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    doc.print(printer)
