"""Receipts. send_receipt takes its mailer as an argument; the default sends through SMTP."""

import smtplib
from email.message import EmailMessage

from . import settings


class SmtpMailer:
    def __init__(self, host=None):
        self.host = host or settings.SMTP_HOST

    def send(self, message):
        with smtplib.SMTP(self.host) as smtp:
            smtp.send_message(message)


def build_receipt(invoice):
    message = EmailMessage()
    message["Subject"] = "Receipt for %s" % invoice["number"]
    total = invoice["amount_cents"] + invoice.get("tax_cents", 0)
    message.set_content("Paid: %.2f" % (total / 100) if total else "Nothing to pay this month")
    return message


def send_receipt(invoice, mailer=None):
    mailer = mailer or SmtpMailer()
    message = build_receipt(invoice)
    mailer.send(message)
    return message["Subject"]
