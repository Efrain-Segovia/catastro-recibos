import os
from datetime import datetime

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


LINE_HEIGHT = 14


def _draw_receipt(c, receipt, items, offset_x, offset_y, width, height):
    x = offset_x + 0.5 * inch
    y = offset_y + height - 0.75 * inch

    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, "Recibo de Catastro")

    c.setFont("Helvetica", 10)
    y -= LINE_HEIGHT
    c.drawString(x, y, f"Folio: {receipt.receipt_number or 'SIN ASIGNAR'}")
    y -= LINE_HEIGHT
    issued = receipt.issued_at or receipt.issue_datetime or datetime.utcnow()
    c.drawString(x, y, f"Lugar/Fecha: {receipt.place} - {issued.strftime('%Y-%m-%d %H:%M')}")

    y -= LINE_HEIGHT
    c.drawString(x, y, f"Nombre: {receipt.payer_name}")
    y -= LINE_HEIGHT
    c.drawString(x, y, f"Domicilio: {receipt.payer_address}")
    y -= LINE_HEIGHT
    c.drawString(x, y, f"Referencia: {receipt.procedure_reference}")

    y -= LINE_HEIGHT
    c.drawString(x, y, "Concepto:")
    y -= LINE_HEIGHT
    for line in receipt.concept_text.splitlines() or [""]:
        c.drawString(x + 12, y, line)
        y -= LINE_HEIGHT

    y -= LINE_HEIGHT / 2
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x, y, "Items")
    y -= LINE_HEIGHT
    c.setFont("Helvetica", 10)
    for item in items:
        c.drawString(x, y, f"- {item.concept}")
        c.drawRightString(offset_x + width - 0.5 * inch, y, f"$ {item.amount:.2f}")
        y -= LINE_HEIGHT

    y -= LINE_HEIGHT / 2
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x, y, f"Total: $ {receipt.total:.2f}")
    y -= LINE_HEIGHT
    c.setFont("Helvetica", 10)
    c.drawString(x, y, f"Total en letras: {receipt.total_in_words}")


def generate_receipt_pdf(receipt, items, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    page_width, page_height = landscape(letter)
    half_width = page_width / 2

    c = canvas.Canvas(output_path, pagesize=landscape(letter))

    _draw_receipt(c, receipt, items, 0, 0, half_width, page_height)
    _draw_receipt(c, receipt, items, half_width, 0, half_width, page_height)

    c.setDash(1, 2)
    c.line(half_width, 0.25 * inch, half_width, page_height - 0.25 * inch)
    c.setDash()
    c.setFont("Helvetica", 9)
    c.drawCentredString(half_width, page_height / 2, "Cortar aquí")

    c.showPage()
    c.save()
