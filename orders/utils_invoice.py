from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from django.conf import settings
import os


def generate_invoice_pdf(order):
    file_name = f"invoice_{order.order_number}.pdf"
    file_path = os.path.join(settings.MEDIA_ROOT, "invoices", file_name)

    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.7 * inch,
    )
    elements = []

    styles = getSampleStyleSheet()
    ink = colors.HexColor("#313E17")
    gold = colors.HexColor("#B08B3C")
    cream = colors.HexColor("#F8F6F1")
    muted = colors.HexColor("#68685F")
    line = colors.HexColor("#E8E2D6")

    brand_style = ParagraphStyle(
        "InvoiceBrand",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.white,
    )
    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=gold,
        alignment=TA_RIGHT,
    )
    body_style = ParagraphStyle(
        "InvoiceBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=muted,
    )
    section_style = ParagraphStyle(
        "InvoiceSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=ink,
    )
    item_style = ParagraphStyle(
        "InvoiceItem",
        parent=body_style,
        textColor=ink,
    )
    header_cell_style = ParagraphStyle(
        "InvoiceHeaderCell",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.white,
    )
    summary_label_style = ParagraphStyle(
        "InvoiceSummaryLabel",
        parent=body_style,
        alignment=TA_RIGHT,
    )
    summary_value_style = ParagraphStyle(
        "InvoiceSummaryValue",
        parent=body_style,
        alignment=TA_RIGHT,
        textColor=ink,
    )
    total_style = ParagraphStyle(
        "InvoiceTotal",
        parent=summary_value_style,
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
    )

    header = Table(
        [[
            Paragraph("LUVARA", brand_style),
            Paragraph("ORDER INVOICE", title_style),
        ]],
        colWidths=[3.5 * inch, 3 * inch],
    )
    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ink),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 18),
        ("RIGHTPADDING", (0, 0), (-1, -1), 18),
        ("TOPPADDING", (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
    ]))
    elements.append(header)
    elements.append(Spacer(1, 0.22 * inch))

    order_info = Table(
        [[
            Paragraph(
                f"<b>Order number</b><br/>{escape(order.order_number)}",
                body_style,
            ),
            Paragraph(
                f"<b>Order date</b><br/>{order.created_at.strftime('%d %b %Y')}",
                body_style,
            ),
            Paragraph(
                f"<b>Payment</b><br/>{escape(order.payment_status)}",
                body_style,
            ),
        ]],
        colWidths=[2.6 * inch, 2 * inch, 1.9 * inch],
    )
    order_info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), cream),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LINEBELOW", (0, 0), (-1, -1), 1, gold),
    ]))
    elements.append(order_info)
    elements.append(Spacer(1, 0.25 * inch))

    address = order.get_shipping_address_snapshot()
    if address:
        address_text = "<br/>".join(
            escape(value)
            for value in (
                address["name"],
                address["phone"],
                address["full_address"],
                f'{address["city"]}, {address["state"]}',
                f'Pincode: {address["pincode"]}',
            )
            if value
        )
        address_card = Table(
            [[
                Paragraph("DELIVER TO", ParagraphStyle(
                    "AddressLabel",
                    parent=body_style,
                    fontName="Helvetica-Bold",
                    fontSize=8,
                    textColor=gold,
                )),
                Paragraph(address_text, body_style),
            ]],
            colWidths=[1.25 * inch, 5.25 * inch],
        )
        address_card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("BOX", (0, 0), (-1, -1), 0.6, line),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 11),
            ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(address_card)
        elements.append(Spacer(1, 0.25 * inch))

    elements.append(Paragraph("ORDER ITEMS", section_style))
    elements.append(Spacer(1, 0.1 * inch))

    data = [[
        Paragraph("ITEM", header_cell_style),
        Paragraph("QTY", header_cell_style),
        Paragraph("UNIT PRICE", header_cell_style),
        Paragraph("AMOUNT", header_cell_style),
    ]]

    for item in order.items.all():
        unit_price = (
            getattr(item, "unit_price", None)
            or getattr(item, "original_price", None)
            or 0
        )
        total = item.total_price or unit_price * item.quantity
        product_name = item.product_name or (
            item.variant.product.name
            if item.variant and item.variant.product
            else "Item"
        )
        item_details = [
            value for value in (
                item.size,
                item.color,
            )
            if value
        ]
        item_description = escape(product_name)
        if item_details:
            item_description += (
                '<br/><font color="#68685F" size="8">'
                + " · ".join(escape(value) for value in item_details)
                + "</font>"
            )
        data.append([
            Paragraph(item_description, item_style),
            str(item.quantity),
            f"INR {unit_price:,.2f}",
            f"INR {total:,.2f}",
        ])

    items_table = Table(
        data,
        colWidths=[3.15 * inch, 0.55 * inch, 1.4 * inch, 1.4 * inch],
        repeatRows=1,
    )
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ink),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, cream]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, line),
        ("ALIGN", (1, 1), (1, -1), "CENTER"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 0.22 * inch))

    taxable_amount = (
        order.subtotal_amount
        - order.discount_amount
        + order.shipping_amount
    )
    summary_data = [
        [Paragraph("Subtotal", summary_label_style), Paragraph(f"INR {order.subtotal_amount:,.2f}", summary_value_style)],
        [Paragraph("Discount", summary_label_style), Paragraph(f"- INR {order.discount_amount:,.2f}", summary_value_style)],
        [Paragraph("Shipping", summary_label_style), Paragraph(f"INR {order.shipping_amount:,.2f}", summary_value_style)],
        [Paragraph("Taxable amount", summary_label_style), Paragraph(f"INR {taxable_amount:,.2f}", summary_value_style)],
        [Paragraph(f"GST ({order.gst_percentage}%)", summary_label_style), Paragraph(f"INR {order.gst_amount:,.2f}", summary_value_style)],
        [Paragraph("TOTAL PAID", ParagraphStyle(
            "InvoiceTotalLabel",
            parent=section_style,
            alignment=TA_RIGHT,
        )), Paragraph(f"INR {order.total_amount:,.2f}", total_style)],
    ]
    summary_table = Table(summary_data, colWidths=[5.1 * inch, 1.4 * inch])
    summary_table.setStyle(TableStyle([
        ("LINEABOVE", (0, -1), (-1, -1), 1, gold),
        ("BACKGROUND", (0, -1), (-1, -1), cream),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, -1), (-1, -1), 10),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.35 * inch))
    elements.append(Paragraph(
        "Thank you for choosing Luvara. We hope you love your purchase.",
        ParagraphStyle(
            "InvoiceThanks",
            parent=body_style,
            alignment=TA_CENTER,
            fontName="Helvetica-Oblique",
            textColor=ink,
        ),
    ))

    def draw_footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(line)
        canvas.line(
            document.leftMargin,
            0.48 * inch,
            A4[0] - document.rightMargin,
            0.48 * inch,
        )
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(muted)
        canvas.drawString(document.leftMargin, 0.3 * inch, "LUVARA STORE")
        canvas.drawRightString(
            A4[0] - document.rightMargin,
            0.3 * inch,
            f"Invoice · {order.order_number}",
        )
        canvas.restoreState()

    doc.build(elements, onFirstPage=draw_footer, onLaterPages=draw_footer)

    return file_path