#!/usr/bin/env python3
"""
Payment Integrity Intelligence — Daily Newsletter Agent
Runs on GitHub Actions at 6am CT. No local machine required.

Sources: Google News RSS (no API key needed)
Compiler: Claude claude-haiku-4-5 via Anthropic API
Delivery: Gmail SMTP
"""

import os
import smtplib
import feedparser
import anthropic
import re
from datetime import datetime, timezone, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ── Configuration ────────────────────────────────────────────────────────────

ANTHROPIC_API_KEY  = os.environ["ANTHROPIC_API_KEY"]
GMAIL_SENDER       = os.environ["GMAIL_SENDER"]
GMAIL_APP_PASSWORD = os.environ["GMAIL_APP_PASSWORD"]
GMAIL_RECIPIENT    = os.environ["GMAIL_RECIPIENT"]

# ── Search Queries ───────────────────────────────────────────────────────────

SEARCH_QUERIES = [
    "payment integrity healthcare",
    "healthcare fraud waste abuse detection",
    "CMS overpayment recovery audit",
    "Medicare Medicaid claims audit RAC",
    "health plan payment accuracy AI",
    "Cotiviti Optum Zelis MultiPlan healthcare",
    "healthcare payer SaaS funding acquisition",
    "payment integrity vendor technology",
    "claims editing prepayment review",
    "healthcare revenue integrity",
]

def fetch_google_news_rss(query: str, max_items: int = 5) -> list[dict]:
    """Pull latest articles from Google News RSS for a given query."""
    encoded = query.replace(" ", "+")
    url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"
    feed = feedparser.parse(url)

    articles = []
    for entry in feed.entries[:max_items]:
        articles.append({
            "title": entry.get("title", ""),
            "source": entry.get("source", {}).get("title", "Unknown"),
            "link": entry.get("link", ""),
            "published": entry.get("published", ""),
            "summary": entry.get("summary", "")[:300],
        })
    return articles


def gather_all_news() -> list[dict]:
    """Run all search queries and deduplicate by title."""
    seen_titles = set()
    all_articles = []

    for query in SEARCH_QUERIES:
        try:
            articles = fetch_google_news_rss(query)
            for article in articles:
                title_key = article["title"].lower()[:60]
                if title_key not in seen_titles:
                    seen_titles.add(title_key)
                    article["query"] = query
                    all_articles.append(article)
        except Exception as e:
            print(f"Search failed for '{query}': {e}")

    print(f"Gathered {len(all_articles)} unique articles across {len(SEARCH_QUERIES)} searches")
    return all_articles


# ── Newsletter Compilation ───────────────────────────────────────────────────

SYSTEM_PROMPT = """You are compiling a daily payment integrity intelligence briefing for Jeff McNeese,
a CEO-level healthcare executive with deep expertise in payment integrity, SaaS platforms, payer operations,
and PE-backed company growth.

Write at the level of a PE-backed executive briefing: sharp, commercially oriented, no fluff.
Avoid buzzwords. Use precise language and clear business judgment.
Do not pad sections — if a day is quiet in a category, say so in one sentence."""

def compile_newsletter(articles: list[dict], date_str: str) -> str:
    """Use Claude to compile raw articles into an executive newsletter."""

    # Format articles for the prompt
    articles_text = ""
    for i, a in enumerate(articles, 1):
        articles_text += f"{i}. [{a['source']}] {a['title']}\n"
        if a['summary']:
            articles_text += f"   {a['summary'][:200]}\n"
        articles_text += f"   URL: {a['link']}\n\n"

    prompt = f"""Today is {date_str}. Below are {len(articles)} articles gathered from news searches on payment integrity topics.
Compile them into an executive briefing using the format below. Only include items that are genuinely relevant — skip anything that is off-topic, redundant, or low-signal.

ARTICLES:
{articles_text}

FORMAT YOUR RESPONSE EXACTLY AS FOLLOWS (use ## for section headers):

# Payment Integrity Intelligence
{date_str}

## Executive Summary
2-3 sentences on the most important themes today. What should Jeff actually pay attention to?

## Policy & Regulatory
CMS, HHS, OIG, or state-level developments. If nothing material: "No significant regulatory updates today."

## Market Intelligence
M&A, funding rounds, partnerships, executive moves, product launches. Flag anything affecting competitive dynamics.

## Technology & Innovation
AI/ML developments, new detection capabilities, platform news. Focus on commercial significance.

## Payer & Provider Dynamics
Specific payer stories, provider pushback, audit activity, payment disputes.

## Strategic Watch
1-2 items worth tracking longer-term — not urgent, but competitively or regulatorily significant.

## Sources
List the most relevant URLs from the articles above.

---
Keep each section to 3-5 sentences or tight bullets. Write as a seasoned operator, not a consultant."""

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2000,
        messages=[
            {"role": "user", "content": prompt}
        ],
        system=SYSTEM_PROMPT,
    )

    return message.content[0].text


# ── Email Delivery ───────────────────────────────────────────────────────────

def build_html(plain_text: str, date_str: str) -> str:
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
            heading = s[3:]
            html_lines.append(
                f'<h2 style="color:#1a365d;border-bottom:2px solid #e2e8f0;'
                f'padding-bottom:6px;margin-top:28px;">{heading}</h2>'
            )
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


def send_email(subject: str, plain_text: str, html_body: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_SENDER
    msg["To"]      = GMAIL_RECIPIENT
    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    print(f"Sending to {GMAIL_RECIPIENT}...")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_SENDER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_SENDER, GMAIL_RECIPIENT, msg.as_string())
    print("✓ Email sent successfully")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ct_offset = timedelta(hours=-5)  # CDT; adjust to -6 for CST if needed
    now_ct = datetime.now(timezone.utc) + ct_offset
    date_str = now_ct.strftime("%B %d, %Y")

    print(f"=== Payment Integrity Newsletter — {date_str} ===")

    print("Gathering news...")
    articles = gather_all_news()

    if not articles:
        print("No articles found. Sending notification.")
        plain = f"# Payment Integrity Intelligence\n{date_str}\n\nNo articles were retrieved today. Please check the workflow logs."
    else:
        print(f"Compiling newsletter from {len(articles)} articles...")
        plain = compile_newsletter(articles, date_str)

    print("\n--- NEWSLETTER PREVIEW ---")
    print(plain[:800])
    print("...\n")

    html = build_html(plain, date_str)
    subject = f"Payment Integrity Intelligence — {date_str}"
    send_email(subject, plain, html)


if __name__ == "__main__":
    main()
