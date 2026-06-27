#!/usr/bin/env python3
"""
Payment Integrity Newsletter Emailer
Reads newsletter content from a file and sends via Gmail SMTP.
Usage: python3 send_newsletter.py <newsletter_content_file>
"""

import smtplib
import json
import sys
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "newsletter_config.json")


def load_config():
    if not os.path.exists(CONFIG_PATH):
        print(f"ERROR: Config file not found at {CONFIG_PATH}")
        print("Please create newsletter_config.json with your Gmail credentials.")
        sys.exit(1)
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def build_html_email(plain_text: str, date_str: str) -> str:
    """Wrap plain text newsletter in clean HTML formatting."""
    lines = plain_text.strip().split("\n")
    html_lines = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            html_lines.append("<br>")
        elif line_stripped.startswith("##"):
            heading = line_stripped.lstrip("#").strip()
            html_lines.append(f'<h2 style="color:#1a365d;border-bottom:2px solid #e2e8f0;padding-bottom:8px;margin-top:28px;">{heading}</h2>')
        elif line_stripped.startswith("#"):
            heading = line_stripped.lstrip("#").strip()
            html_lines.append(f'<h1 style="color:#1a365d;">{heading}</h1>')
        elif line_stripped.startswith("**") and line_stripped.endswith("**"):
            text = line_stripped.strip("*")
            html_lines.append(f'<p><strong>{text}</strong></p>')
        elif line_stripped.startswith("- ") or line_stripped.startswith("• "):
            text = line_stripped[2:]
            html_lines.append(f'<li style="margin-bottom:6px;">{text}</li>')
        elif line_stripped.startswith("http"):
            html_lines.append(f'<p><a href="{line_stripped}" style="color:#2b6cb0;">{line_stripped}</a></p>')
        else:
            html_lines.append(f'<p style="margin:8px 0;line-height:1.6;">{line_stripped}</p>')

    body_html = "\n".join(html_lines)

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family:Georgia,serif;max-width:680px;margin:0 auto;padding:24px;color:#2d3748;background:#ffffff;">
  <div style="background:#1a365d;color:white;padding:24px 28px;border-radius:8px 8px 0 0;margin-bottom:0;">
    <h1 style="margin:0;font-size:22px;letter-spacing:0.5px;">Payment Integrity Intelligence</h1>
    <p style="margin:6px 0 0;font-size:13px;opacity:0.85;">{date_str} &nbsp;·&nbsp; Daily Briefing</p>
  </div>
  <div style="border:1px solid #e2e8f0;border-top:none;padding:28px;border-radius:0 0 8px 8px;">
    {body_html}
  </div>
  <p style="font-size:11px;color:#a0aec0;text-align:center;margin-top:20px;">
    Compiled by your Industry News Agent &nbsp;·&nbsp; Delivered daily at 6:00 AM CT
  </p>
</body>
</html>"""


def send_email(subject: str, body_text: str, config: dict):
    date_str = datetime.now().strftime("%B %d, %Y")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config["sender_email"]
    msg["To"] = config["recipient_email"]

    # Plain text fallback
    part1 = MIMEText(body_text, "plain")
    # HTML version
    html_body = build_html_email(body_text, date_str)
    part2 = MIMEText(html_body, "html")

    msg.attach(part1)
    msg.attach(part2)

    print(f"Connecting to Gmail SMTP...")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(config["sender_email"], config["app_password"])
        server.sendmail(config["sender_email"], config["recipient_email"], msg.as_string())

    print(f"✓ Newsletter sent to {config['recipient_email']}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 send_newsletter.py <newsletter_content_file>")
        sys.exit(1)

    content_file = sys.argv[1]
    if not os.path.exists(content_file):
        print(f"ERROR: Content file not found: {content_file}")
        sys.exit(1)

    with open(content_file, "r") as f:
        newsletter_content = f.read()

    config = load_config()
    date_str = datetime.now().strftime("%B %d, %Y")
    subject = f"Payment Integrity Intelligence — {date_str}"

    send_email(subject, newsletter_content, config)


if __name__ == "__main__":
    main()
