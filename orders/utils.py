import random
import string
from html import escape
from email.utils import parseaddr

from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.conf import settings


# -------------------------------
# Generate Order Number
# Example: ODR83920147
# -------------------------------
def generate_order_number():
    return "ODR" + "".join(random.choices(string.digits, k=8))


# -------------------------------
# Send Invoice Email (with GST info)
# -------------------------------
def send_order_invoice_email(order, pdf_path):
    subject = f"Invoice for your Order {order.order_number}"
    customer_email = escape(order.user.email)
    order_number = escape(order.order_number)
    _, sender_email = parseaddr(settings.DEFAULT_FROM_EMAIL)
    items_html = []
    items_text = []

    for item in order.items.all():
        product_name = item.product_name or (
            item.variant.product.name
            if item.variant and item.variant.product
            else "Item"
        )
        item_total = item.total_price or item.unit_price * item.quantity
        items_html.append(
            f"""
            <tr>
              <td style="padding:14px 12px;border-bottom:1px solid #eee8dc;color:#30352b;">
                <strong>{escape(product_name)}</strong>
                <div style="padding-top:4px;color:#777;font-size:12px;">
                  {escape(item.size or "")}{f" · {escape(item.color)}" if item.color else ""}
                </div>
              </td>
              <td style="padding:14px 12px;border-bottom:1px solid #eee8dc;text-align:center;color:#555;">
                {item.quantity}
              </td>
              <td style="padding:14px 12px;border-bottom:1px solid #eee8dc;text-align:right;color:#555;">
                ₹{item.unit_price:,.2f}
              </td>
              <td style="padding:14px 12px;border-bottom:1px solid #eee8dc;text-align:right;color:#30352b;font-weight:600;">
                ₹{item_total:,.2f}
              </td>
            </tr>
            """
        )
        items_text.append(
            f"- {product_name} | Qty: {item.quantity} | "
            f"₹{item.unit_price:,.2f} each | ₹{item_total:,.2f}"
        )

    text_message = f"""Hello {order.user.email},

Thank you for choosing Luvara. Your order is confirmed.

Order number: {order.order_number}

Items:
{chr(10).join(items_text)}

Subtotal: ₹{order.subtotal_amount:,.2f}
Discount: -₹{order.discount_amount:,.2f}
Shipping: ₹{order.shipping_amount:,.2f}
GST ({order.gst_percentage}%): ₹{order.gst_amount:,.2f}
Total paid: ₹{order.total_amount:,.2f}

Your detailed invoice is attached as a PDF.

Warm regards,
Luvara Store
{settings.DEFAULT_FROM_EMAIL}
"""

    html_message = f"""
    <!doctype html>
    <html>
      <body style="margin:0;padding:24px 12px;background:#f5f3ee;font-family:Arial,Helvetica,sans-serif;color:#30352b;">
        <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:640px;margin:0 auto;background:#ffffff;border:1px solid #e8e2d6;">
          <tr>
            <td style="padding:30px 32px;background:#313e17;color:#ffffff;">
              <div style="font-family:Georgia,serif;font-size:27px;letter-spacing:3px;">LUVARA</div>
              <div style="padding-top:7px;color:#e3c77e;font-size:11px;letter-spacing:2px;">A LITTLE SOMETHING LOVELY</div>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              <div style="color:#b08b3c;font-size:12px;font-weight:bold;letter-spacing:1.5px;">ORDER CONFIRMED</div>
              <h1 style="margin:10px 0 8px;font-family:Georgia,serif;font-size:27px;font-weight:normal;color:#313e17;">Thank you for your order</h1>
              <p style="margin:0 0 22px;color:#68685f;font-size:14px;line-height:1.7;">
                Hello {customer_email}, we’re delighted you chose Luvara. Your order is confirmed and we’re preparing it with care.
              </p>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin-bottom:24px;background:#f8f6f1;">
                <tr>
                  <td style="padding:14px 16px;color:#777;font-size:12px;">ORDER NUMBER</td>
                  <td style="padding:14px 16px;text-align:right;color:#313e17;font-size:14px;font-weight:bold;">{order_number}</td>
                </tr>
              </table>
              <h2 style="margin:0 0 10px;color:#313e17;font-family:Georgia,serif;font-size:18px;font-weight:normal;">Your items</h2>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse;font-size:13px;">
                <thead>
                  <tr style="background:#f8f6f1;color:#777;font-size:10px;letter-spacing:.7px;">
                    <th align="left" style="padding:11px 12px;">ITEM</th>
                    <th align="center" style="padding:11px 12px;">QTY</th>
                    <th align="right" style="padding:11px 12px;">PRICE</th>
                    <th align="right" style="padding:11px 12px;">TOTAL</th>
                  </tr>
                </thead>
                <tbody>
                  {"".join(items_html)}
                </tbody>
              </table>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin-top:20px;font-size:13px;">
                <tr><td style="padding:6px 0;color:#68685f;">Subtotal</td><td align="right" style="padding:6px 0;">₹{order.subtotal_amount:,.2f}</td></tr>
                <tr><td style="padding:6px 0;color:#68685f;">Discount</td><td align="right" style="padding:6px 0;color:#527342;">− ₹{order.discount_amount:,.2f}</td></tr>
                <tr><td style="padding:6px 0;color:#68685f;">Shipping</td><td align="right" style="padding:6px 0;">₹{order.shipping_amount:,.2f}</td></tr>
                <tr><td style="padding:6px 0;color:#68685f;">GST ({order.gst_percentage}%)</td><td align="right" style="padding:6px 0;">₹{order.gst_amount:,.2f}</td></tr>
                <tr>
                  <td style="padding:15px 0 5px;border-top:1px solid #dcd5c7;color:#313e17;font-size:16px;font-weight:bold;">Total paid</td>
                  <td align="right" style="padding:15px 0 5px;border-top:1px solid #dcd5c7;color:#313e17;font-size:18px;font-weight:bold;">₹{order.total_amount:,.2f}</td>
                </tr>
              </table>
              <p style="margin:24px 0 0;padding:15px 17px;background:#f8f6f1;color:#68685f;font-size:13px;line-height:1.6;">
                Your detailed invoice is attached as a PDF for your records. If you need help, simply reply to this email.
              </p>
              <p style="margin:24px 0 0;color:#68685f;font-size:13px;line-height:1.7;">
                With love,<br><strong style="color:#313e17;">Team Luvara</strong>
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:17px 32px;background:#f8f6f1;color:#858277;font-size:11px;line-height:1.6;">
              Luvara Store · <a href="mailto:{escape(sender_email)}" style="color:#7d642e;text-decoration:none;">{escape(settings.DEFAULT_FROM_EMAIL)}</a>
            </td>
          </tr>
        </table>
      </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[order.user.email],
    )
    email.attach_alternative(html_message, "text/html")

    if pdf_path:
        email.attach_file(pdf_path)

    email.send(fail_silently=False)




# -------------------------------
# Send Admin Alert on New Order
# -------------------------------
def send_admin_new_order_alert(order):
    subject = f"New Order Received - {order.order_number}"
    order_number = escape(order.order_number)
    customer_email = escape(order.user.email)
    customer_name = escape(order.shipping_name or order.user.email)
    customer_phone = escape(order.shipping_phone or "Not provided")
    address = order.get_shipping_address_snapshot() or {}
    address_html = "<br/>".join(
        escape(value)
        for value in (
            address.get("full_address", ""),
            ", ".join(filter(None, (address.get("city", ""), address.get("state", "")))),
            address.get("pincode", ""),
        )
        if value
    ) or "No delivery address provided"
    item_rows = []
    item_lines = []

    for item in order.items.all():
        product_name = item.product_name or (
            item.variant.product.name
            if item.variant and item.variant.product
            else "Item"
        )
        item_total = item.total_price or item.unit_price * item.quantity
        item_rows.append(
            f"""
            <tr>
              <td style="padding:12px;border-bottom:1px solid #e8e2d6;color:#30352b;">
                <strong>{escape(product_name)}</strong>
                <div style="padding-top:4px;color:#777;font-size:12px;">
                  {escape(item.size or "")}{f" · {escape(item.color)}" if item.color else ""}
                </div>
              </td>
              <td style="padding:12px;border-bottom:1px solid #e8e2d6;text-align:center;">{item.quantity}</td>
              <td style="padding:12px;border-bottom:1px solid #e8e2d6;text-align:right;">₹{item_total:,.2f}</td>
            </tr>
            """
        )
        item_lines.append(
            f"- {product_name} | Qty: {item.quantity} | ₹{item_total:,.2f}"
        )

    message = f"""A new order has been placed.

Order number: {order.order_number}
Customer: {order.shipping_name or order.user.email} ({order.user.email})
Phone: {order.shipping_phone or "Not provided"}
Delivery address: {address.get("full_address", "")} {address.get("city", "")}, {address.get("state", "")} {address.get("pincode", "")}

Items:
{chr(10).join(item_lines)}

Subtotal: ₹{order.subtotal_amount:,.2f}
Discount: -₹{order.discount_amount:,.2f}
Shipping: ₹{order.shipping_amount:,.2f}
GST: ₹{order.gst_amount:,.2f}
Total: ₹{order.total_amount:,.2f}
Payment: {order.payment_method} · {order.payment_status}

Please check the admin dashboard for order details.
"""
    html_message = f"""
    <!doctype html>
    <html>
      <body style="margin:0;padding:24px 12px;background:#f5f3ee;font-family:Arial,Helvetica,sans-serif;color:#30352b;">
        <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:680px;margin:0 auto;background:#ffffff;border:1px solid #e8e2d6;">
          <tr>
            <td style="padding:26px 30px;background:#313e17;color:#ffffff;">
              <div style="font-family:Georgia,serif;font-size:24px;letter-spacing:3px;">LUVARA</div>
              <div style="padding-top:6px;color:#e3c77e;font-size:11px;letter-spacing:1.5px;">ADMIN ORDER NOTIFICATION</div>
            </td>
          </tr>
          <tr>
            <td style="padding:28px 30px;">
              <div style="color:#b08b3c;font-size:11px;font-weight:bold;letter-spacing:1.5px;">NEW ORDER</div>
              <h1 style="margin:8px 0 18px;font-family:Georgia,serif;font-size:25px;font-weight:normal;color:#313e17;">An order is ready to process</h1>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin-bottom:20px;background:#f8f6f1;">
                <tr>
                  <td style="padding:13px 15px;color:#777;font-size:11px;">ORDER NUMBER</td>
                  <td style="padding:13px 15px;text-align:right;color:#313e17;font-size:14px;font-weight:bold;">{order_number}</td>
                </tr>
                <tr>
                  <td style="padding:0 15px 13px;color:#777;font-size:11px;">PAYMENT</td>
                  <td style="padding:0 15px 13px;text-align:right;color:#313e17;font-size:13px;font-weight:bold;">{escape(order.payment_method)} · {escape(order.payment_status)}</td>
                </tr>
              </table>
              <h2 style="margin:0 0 9px;color:#313e17;font-family:Georgia,serif;font-size:17px;font-weight:normal;">Customer & delivery</h2>
              <div style="padding:14px 16px;border:1px solid #e8e2d6;color:#555;font-size:13px;line-height:1.7;">
                <strong style="color:#30352b;">{customer_name}</strong><br/>
                <a href="mailto:{customer_email}" style="color:#7d642e;text-decoration:none;">{customer_email}</a><br/>
                {customer_phone}<br/>
                {address_html}
              </div>
              <h2 style="margin:22px 0 9px;color:#313e17;font-family:Georgia,serif;font-size:17px;font-weight:normal;">Order items</h2>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse;font-size:13px;">
                <thead>
                  <tr style="background:#313e17;color:#fff;font-size:10px;letter-spacing:.7px;">
                    <th align="left" style="padding:10px 12px;">ITEM</th>
                    <th align="center" style="padding:10px 12px;">QTY</th>
                    <th align="right" style="padding:10px 12px;">AMOUNT</th>
                  </tr>
                </thead>
                <tbody>{"".join(item_rows)}</tbody>
              </table>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin-top:16px;font-size:13px;">
                <tr><td style="padding:5px 0;color:#68685f;">Subtotal</td><td align="right">₹{order.subtotal_amount:,.2f}</td></tr>
                <tr><td style="padding:5px 0;color:#68685f;">Discount</td><td align="right" style="color:#527342;">− ₹{order.discount_amount:,.2f}</td></tr>
                <tr><td style="padding:5px 0;color:#68685f;">Shipping</td><td align="right">₹{order.shipping_amount:,.2f}</td></tr>
                <tr><td style="padding:5px 0;color:#68685f;">GST</td><td align="right">₹{order.gst_amount:,.2f}</td></tr>
                <tr>
                  <td style="padding:13px 0 4px;border-top:1px solid #dcd5c7;color:#313e17;font-size:15px;font-weight:bold;">TOTAL</td>
                  <td align="right" style="padding:13px 0 4px;border-top:1px solid #dcd5c7;color:#313e17;font-size:17px;font-weight:bold;">₹{order.total_amount:,.2f}</td>
                </tr>
              </table>
              <p style="margin:22px 0 0;color:#858277;font-size:12px;">Please review and process this order from the admin dashboard.</p>
            </td>
          </tr>
        </table>
      </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=["officialluvara@gmail.com"],  #  change if needed
    )
    email.attach_alternative(html_message, "text/html")
    email.send(fail_silently=False)
