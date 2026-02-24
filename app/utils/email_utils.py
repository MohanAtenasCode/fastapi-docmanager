import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")


def send_approval_email(to_email: str, document_id: int):
    msg = EmailMessage()
    msg["Subject"] = "Document Approved"
    msg["From"] = SMTP_USER
    msg["To"] = to_email
    msg.set_content(f"Your document (ID: {document_id}) has been approved.")

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)