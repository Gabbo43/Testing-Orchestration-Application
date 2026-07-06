from datetime import datetime, timezone

from opdvertex.modules.notes.pdf import generate_prescription_pdf


def test_generates_valid_pdf_bytes():
    pdf_bytes = generate_prescription_pdf(
        "Jane Doe", ["Paracetamol 500mg PRN"], datetime.now(timezone.utc)
    )

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 0


def test_generates_pdf_with_no_medications():
    pdf_bytes = generate_prescription_pdf("Jane Doe", [], datetime.now(timezone.utc))

    assert pdf_bytes.startswith(b"%PDF")
