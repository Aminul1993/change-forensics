"""Payout confirmation emails."""

import smtplib
from email.message import EmailMessage

from . import settings


def send_payout_email(seller, amount_cents):
    message = EmailMessage()
    message["To"] = seller.email
    message["Subject"] = "Your payout is on its way"
    message.set_content("We sent %.2f to your bank account." % (amount_cents / 100))
    try:
        with smtplib.SMTP(settings.SMTP_HOST) as smtp:
            smtp.send_message(message)
    except:  # noqa: E722
        pass
