#!/usr/bin/env python3
"""
Payment Integrity Newsletter — Mac-side email sender.
Checks for today's newsletter file and sends it via Gmail SMTP.
Run this at 6:05 AM CT via launchd (installed separately).
"""

import smtplib
import json
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "newsletter_config.json")
NEWSLETTER_PATH = os.path.join(BASE_DIR, "todays_newsletter.txt")
SENT_LOG_PATH = os.path.join(BASE_DIR, "send_log.txt")


def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(SENT_LOG_PATH, "a") as f:
        f.write(line + "\n")


def build_html(plain_text, date_str):
    lines = plain_text.strip().split("\n")
    html_lines = []
    in_list = False

    for line in lines:
        s = line.strip()
        if not s:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append("<br>")
        elif s.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h2 style="color:#1a365d;border-bottom:2px solid #e2e8f0;padding-bottom:6px;margin-top:28px;">{s[3:]}</h2>')
        elif s.startswith("# "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h1 style="color:#1a365d;margin-bottom:4px;">{s[2:]}</h1>')
        elif s.startswith("- ") or s.startswith("• "):
            if not in_list:
                html_lines.append('<ul style="margin:8px 0;padding-left:20px;">')
                in_list = True
            html_lines.append(f'<li style="margin-bottom:6px;line-height:1.6;">{s[2:]}</li>')
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<p style="margin:8px 0;line-height:1.6;">{s}</p>')

    if in_list:
        html_lines.append("</ul>")

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="font-family:Georgia,serif;max-width:680px;margin:0 auto;padding:24px;color:#2d3748;background:#fff;">
  <div style="background:#1a365d;color:white;padding:24px 28px;border-radius:8px 8px 0 0;">
    <h1 style="margin:0;font-size:22px;letter-spacing:0.5px;">Payment Integrity Intelligence</h1>
    <p style="margin:6px 0 0;font-size:13px;opacity:0.85;">{date_str} &nbsp;·&nbsp; Daily Briefing</p>
  </div>
  <div style="border:1px solid #e2e8f0;border-top:none;padding:28px;border-radius:0 0 8px 8px;">
    {"".join(html_lines)}
  </div>
  <p style="font-size:11px;color:#a0aec0;text-align:center;margin-top:20px;">
    Compiled by your Industry News Agent &nbsp;·&nbsp; Delivered daily at 6:00 AM CT
  </p>
</body>
</html>"""


def send_email():
    if not os.path.exists(NEWSLETTER_PATH):
        log("Newsletter file not found — skipping send.")
        sys.exit(0)

    # Check if already sent today
    today = datetime.now().strftime("%Y-%m-%d")
    if os.path.exists(SENT_LOG_PATH):
        with open(SENT_LOG_PATH, "r") as f:
            if f"[{today}" in f.read() and "Sent successfully" in open(SENT_LOG_PATH).read():
                log("Already sent today — skipping.")
                sys.exit(0)

    with open(NEWSLETTER_PATH, "r") as f:
        content = f.read().strip()

    if not content:
        log("Newsletter file is empty — skipping send.")
        sys.exit(0)

    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)

    date_str = datetime.now().strftime("%B %d, %Y")
    subject = f"Payment Integrity Intelligence — {date_str}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config["sender_email"]
    msg["To"] = config["recipient_email"]
    msg.attach(MIMEText(content, "plain"))
    msg.attach(MIMEText(build_html(content, date_str), "html"))

    log(f"Connecting to smtp.gmail.com...")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(config["sender_email"], config["app_password"])
        server.sendmail(config["sender_email"], config["recipient_email"], msg.as_string())

    log(f"Sent successfully to {config['recipient_email']}")

    # Clear newsletter file after sending so it doesn't re-send
    with open(NEWSLETTER_PATH, "w") as f:
        f.write("")


if __name__ == "__main__":
    try:
        send_email()
    except Exception as e:
        log(f"ERROR: {e}")
        sys.exit(1)
