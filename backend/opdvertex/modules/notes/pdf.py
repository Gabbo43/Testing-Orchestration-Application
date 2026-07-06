import io
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def generate_prescription_pdf(
    patient_name: str, medications: list[str], approved_at: datetime
) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(72, height - 72, "OPD-Vertex Prescription")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(72, height - 100, f"Patient: {patient_name}")
    pdf.drawString(72, height - 118, f"Approved: {approved_at.strftime('%Y-%m-%d %H:%M UTC')}")

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(72, height - 150, "Medications")

    pdf.setFont("Helvetica", 11)
    y = height - 172
    if medications:
        for medication in medications:
            pdf.drawString(90, y, f"- {medication}")
            y -= 18
    else:
        pdf.drawString(90, y, "No medications prescribed.")

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
