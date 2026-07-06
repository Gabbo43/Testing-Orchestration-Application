import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from opdvertex.core.config import settings


class EmailDeliveryError(Exception):
    pass


class EmailSender:
    def send_prescription(self, to_email: str, patient_name: str, pdf_bytes: bytes) -> None:
        message = MIMEMultipart()
        message["From"] = settings.email_from_address
        message["To"] = to_email
        message["Subject"] = "Your Prescription from OPD-Vertex"
        message.attach(
            MIMEText(f"Dear {patient_name},\n\nYour prescription is attached.\n\nOPD-Vertex")
        )

        attachment = MIMEApplication(pdf_bytes, _subtype="pdf")
        attachment.add_header("Content-Disposition", "attachment", filename="prescription.pdf")
        message.attach(attachment)

        try:
            with smtplib.SMTP(settings.email_smtp_host, settings.email_smtp_port, timeout=10) as smtp:
                smtp.send_message(message)
        except OSError as exc:
            raise EmailDeliveryError(str(exc)) from exc
