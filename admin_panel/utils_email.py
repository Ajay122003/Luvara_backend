from html import escape

from django.core.mail import EmailMultiAlternatives, EmailMessage
from django.conf import settings
import random
import logging

logger = logging.getLogger(__name__)

# =========================
# OTP GENERATOR
# =========================
def generate_otp():
    return str(random.randint(100000, 999999))


# =========================
# ADMIN OTP EMAIL
# =========================
def send_admin_otp_email(admin_user, otp):
    subject = "Luvara Admin Login OTP"
    text_message = f"Your OTP is: {otp}"
    logo_url = "https://i.postimg.cc/9w73g34h/logo.png"

    html_message = f"""
    <div style="background:#f4f4f4; padding:40px 0; font-family:'Segoe UI', sans-serif;">
      <div style="max-width:520px; margin:auto; background:#ffffff;
                  padding:35px; border-radius:14px;
                  box-shadow:0 8px 30px rgba(0,0,0,0.08);">

        <div style="text-align:center; margin-bottom:20px;">
          <img src="{logo_url}" width="110" alt="Luvara Store"/>
        </div>

        <h1 style="text-align:center; letter-spacing:2px;">LUVARA ADMIN</h1>
        <p style="text-align:center; color:#777;">Secure Login Verification</p>

        <p>Hello <b>{admin_user.email}</b>,</p>
        <p>Your admin login OTP is:</p>

        <div style="text-align:center; margin:30px 0;">
          <div style="background:#000; color:#fff;
                      font-size:32px; font-weight:800;
                      padding:15px 30px; border-radius:10px;
                      letter-spacing:8px;">
            {otp}
          </div>
        </div>

        <p>This OTP is valid for <b>5 minutes</b>.</p>

        <p style="font-size:12px; color:#aaa; text-align:center;">
          © 2025 Luvara Store
        </p>
      </div>
    </div>
    """

    try:
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[admin_user.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)

        print(" ADMIN OTP MAIL SENT")
        return True

    except Exception as e:
        print(" ADMIN OTP MAIL ERROR:", e)
        logger.error(f"Admin OTP mail error: {e}")
        return False


# =========================
# ORDER STATUS UPDATE EMAIL
# =========================
def send_order_status_update_email(order):
    status_label = order.status.replace("_", " ").title()
    subject = f"Order Update - {order.order_number}"
    address = order.get_shipping_address_snapshot() or {}
    customer_email = escape(order.user.email)
    order_number = escape(order.order_number)
    courier_name = escape(order.courier_name or "Not assigned yet")
    tracking_id = escape(order.tracking_id or "Not available yet")
    address_html = "<br/>".join(
        escape(value)
        for value in (
            address.get("name", ""),
            address.get("phone", ""),
            address.get("full_address", ""),
            ", ".join(filter(None, (address.get("city", ""), address.get("state", "")))),
            address.get("pincode", ""),
        )
        if value
    ) or "Delivery address is unavailable"
    message = f"""Hello {order.user.email},

Your order status has been updated.

Order number: {order.order_number}
Current status: {status_label}
Courier: {order.courier_name or "Not assigned yet"}
Tracking ID: {order.tracking_id or "Not available yet"}

Delivery address:
{address.get("name", "")}
{address.get("phone", "")}
{address.get("full_address", "")}
{address.get("city", "")}, {address.get("state", "")} {address.get("pincode", "")}

Thank you for shopping with Luvara Store.
"""
    headline = (
        "Your order is on its way"
        if order.status in ("SHIPPED", "OUT_FOR_DELIVERY")
        else f"Order update: {status_label}"
    )
    html_message = f"""
    <!doctype html>
    <html>
      <body style="margin:0;padding:24px 12px;background:#f5f3ee;font-family:Arial,Helvetica,sans-serif;color:#30352b;">
        <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e8e2d6;">
          <tr>
            <td style="padding:27px 30px;background:#313e17;color:#ffffff;">
              <div style="font-family:Georgia,serif;font-size:25px;letter-spacing:3px;">LUVARA</div>
              <div style="padding-top:6px;color:#e3c77e;font-size:11px;letter-spacing:1.5px;">YOUR ORDER UPDATE</div>
            </td>
          </tr>
          <tr>
            <td style="padding:30px;">
              <div style="color:#b08b3c;font-size:11px;font-weight:bold;letter-spacing:1.5px;">HELLO {customer_email}</div>
              <h1 style="margin:9px 0 10px;font-family:Georgia,serif;font-size:25px;font-weight:normal;color:#313e17;">{escape(headline)}</h1>
              <p style="margin:0 0 22px;color:#68685f;font-size:14px;line-height:1.7;">There’s an update on your Luvara order. Here are the latest details.</p>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="margin-bottom:22px;background:#f8f6f1;">
                <tr>
                  <td style="padding:13px 15px;color:#777;font-size:11px;">ORDER NUMBER</td>
                  <td style="padding:13px 15px;text-align:right;color:#313e17;font-size:14px;font-weight:bold;">{order_number}</td>
                </tr>
                <tr>
                  <td style="padding:0 15px 14px;color:#777;font-size:11px;">CURRENT STATUS</td>
                  <td style="padding:0 15px 14px;text-align:right;">
                    <span style="display:inline-block;padding:6px 11px;background:#e9efdf;color:#40552b;font-size:12px;font-weight:bold;">{escape(status_label)}</span>
                  </td>
                </tr>
              </table>
              <h2 style="margin:0 0 9px;color:#313e17;font-family:Georgia,serif;font-size:17px;font-weight:normal;">Shipping details</h2>
              <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="border:1px solid #e8e2d6;">
                <tr>
                  <td style="width:35%;padding:12px 14px;border-bottom:1px solid #e8e2d6;color:#777;font-size:12px;">Courier</td>
                  <td style="padding:12px 14px;border-bottom:1px solid #e8e2d6;color:#30352b;font-size:13px;font-weight:bold;">{courier_name}</td>
                </tr>
                <tr>
                  <td style="padding:12px 14px;color:#777;font-size:12px;">Tracking ID</td>
                  <td style="padding:12px 14px;color:#30352b;font-size:13px;font-weight:bold;">{tracking_id}</td>
                </tr>
              </table>
              <h2 style="margin:22px 0 9px;color:#313e17;font-family:Georgia,serif;font-size:17px;font-weight:normal;">Delivery address</h2>
              <div style="padding:14px 16px;background:#f8f6f1;color:#555;font-size:13px;line-height:1.7;">{address_html}</div>
              <p style="margin:24px 0 0;color:#68685f;font-size:13px;line-height:1.7;">
                Thank you for shopping with Luvara.<br/><strong style="color:#313e17;">Warm regards, Team Luvara</strong>
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:16px 30px;background:#f8f6f1;color:#858277;font-size:11px;">
              Questions? Reply to this email and we’ll be happy to help.
            </td>
          </tr>
        </table>
      </body>
    </html>
    """

    try:
        email = EmailMultiAlternatives(
            subject=subject,
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[order.user.email],
        )
        email.attach_alternative(html_message, "text/html")
        email.send(fail_silently=False)

        print(" ORDER STATUS MAIL SENT")
        return True

    except Exception as e:
        print(" ORDER STATUS MAIL ERROR:", e)
        logger.error(f"Order mail error: {e}")
        return False
