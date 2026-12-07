"""
emailer.py - Third-party API integration (SendGrid email API).
 
The browser never talks to SendGrid. The browser asks Flask, Flask calls
SendGrid from the server, so the API key never leaves the server.
"""
 
import os
import requests
 
SENDGRID_URL = "https://api.sendgrid.com/v3/mail/send"
 
 
class EmailError(Exception):
    """Raised with a user-friendly message when sending fails."""
 
 
def build_quote_email(quote, business_name):
    """Plain-text body for the customer."""
    return (
        f"Hi {quote['customer_name']},\n\n"
        f"Thank you for considering {business_name}. Here is your painting estimate "
        f"(Quote #{quote['id']}):\n\n"
        f"  Paintable area:  {quote['paint_area']} sq ft\n"
        f"  Paint:           {quote['gallons']} gal ({quote['paint_grade']})  ${quote['paint_cost']:,.2f}\n"
        f"  Supplies:        ${quote['supplies_cost']:,.2f}\n"
        f"  Labor:           {quote['labor_hours']} hrs  ${quote['labor_cost']:,.2f}\n"
        f"  Tax:             ${quote['tax']:,.2f}\n"
        f"  ---------------------------------\n"
        f"  TOTAL:           ${quote['total']:,.2f}\n\n"
        f"This estimate is valid for 30 days. Reply to this email to book your job.\n\n"
        f"{business_name}\n"
    )
 
 
def send_quote_email(quote):
    """Send the quote to the customer. Raises EmailError on any failure."""
    api_key = os.getenv("SENDGRID_API_KEY")
    sender = os.getenv("SENDER_EMAIL")
    business_name = os.getenv("BUSINESS_NAME", "QuickQuote Painting")
 
    if not api_key or not sender:
        raise EmailError("Email isn't set up yet. Add SENDGRID_API_KEY and SENDER_EMAIL to your .env file.")
    if not quote.get("customer_email"):
        raise EmailError("This quote has no customer email address.")
 
    payload = {
        "personalizations": [{"to": [{"email": quote["customer_email"]}]}],
        "from": {"email": sender, "name": business_name},
        "subject": f"Your painting estimate from {business_name} (Quote #{quote['id']})",
        "content": [{"type": "text/plain", "value": build_quote_email(quote, business_name)}],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
 
    try:
        response = requests.post(SENDGRID_URL, json=payload, headers=headers, timeout=10)
    except requests.RequestException:
        raise EmailError("Couldn't reach the email service. Check your internet connection and try again.")
 
    # SendGrid returns 202 Accepted on success
    if response.status_code != 202:
        if response.status_code in (401, 403):
            raise EmailError("The email service rejected our API key or sender address.")
        raise EmailError(f"The email service returned an error (code {response.status_code}).")