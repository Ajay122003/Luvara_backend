import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

import tempfile
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from django.test import override_settings
from django.core import mail
from orders.utils import send_order_invoice_email
from orders.utils_invoice import generate_invoice_pdf

item = SimpleNamespace(
    product_name="Wine berry", variant=None, size="M", color="",
    quantity=1, unit_price=Decimal("2625.00"),
    total_price=Decimal("2625.00"), original_price=Decimal("3500.00"),
)

class Items:
    def all(self):
        return [item]

order = SimpleNamespace(
    order_number="ODR34790277",
    user=SimpleNamespace(email="customer@example.com"),
    created_at=datetime(2026, 12, 12),
    payment_status="PAID",
    subtotal_amount=Decimal("2625.00"),
    discount_amount=Decimal("0.00"),
    shipping_amount=Decimal("100.00"),
    gst_percentage=Decimal("5.00"),
    gst_amount=Decimal("136.25"),
    total_amount=Decimal("2861.25"),
    items=Items(),
    get_shipping_address_snapshot=lambda: {
        "name": "Marvel Clothing Company", "phone": "9994447435",
        "full_address": "Dharapuram - Palladam Road",
        "city": "Palladam", "state": "Tamil Nadu", "pincode": "641029",
    },
)

out = os.path.abspath("preview")
os.makedirs(out, exist_ok=True)

with override_settings(MEDIA_ROOT=out,
                       EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
    pdf_path = generate_invoice_pdf(order)
    send_order_invoice_email(order, pdf_path)
    html = mail.outbox[0].alternatives[0][0]
    with open(os.path.join(out, "email_preview.html"), "w", encoding="utf-8") as f:
        f.write(html)

print("PDF:", pdf_path)
print("Email HTML:", os.path.join(out, "email_preview.html"))