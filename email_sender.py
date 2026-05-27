import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone
from report_builder import build_report


# ── Config — loaded dynamically with placeholders ──
try:
    from config import GMAIL_SENDER, GMAIL_APP_PASSWORD as CONFIG_APP_PASSWORD, RECIPIENT_EMAIL
except ImportError:
    GMAIL_SENDER = None
    CONFIG_APP_PASSWORD = None
    RECIPIENT_EMAIL = None

GMAIL_ADDRESS = GMAIL_SENDER or "your-email@gmail.com"       # Gmail you're sending FROM
GMAIL_APP_PASSWORD = CONFIG_APP_PASSWORD or "your-gmail-app-password"   # 16-char App Password

if RECIPIENT_EMAIL:
    RECIPIENTS = [email.strip() for email in RECIPIENT_EMAIL.split(",") if email.strip()]
else:
    RECIPIENTS = [
        "your-email@gmail.com",                  # Default recipient fallback
    ]


def send_report():
    print("=== Email Sender Starting ===")

    # ── Build the report ──
    print("Building report...")
    html = build_report()

    # Save a preview file locally so the user can open it in a browser
    try:
        with open("report_preview.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Compiled report saved to local preview file: 'report_preview.html'")
    except Exception as e:
        print(f"[WARNING] Failed to save local preview file: {e}")

    date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    subject = f"Market Intelligence Report - {date_str}"

    # ── Check if using default placeholders ──
    if GMAIL_ADDRESS == "your-email@gmail.com" or GMAIL_APP_PASSWORD == "your-gmail-app-password":
        print("\n[INFO] GMAIL SMTP credentials are configured as default placeholders.")
        print("[INFO] Bypassing mail dispatch. Open 'report_preview.html' in your browser to view your AI report locally!")
        return

    # ── Compose the email ──
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = ", ".join(RECIPIENTS)

    # Plain text fallback
    plain_text = (
        f"Market Intelligence Report — {date_str}\n\n"
        "Please view this email in an HTML-compatible email client.\n\n"
        "This report contains updates for all of your configured e-commerce brands."
    )

    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html, "html"))

    # ── Send via Gmail SMTP ──
    print(f"Sending to: {', '.join(RECIPIENTS)}")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, RECIPIENTS, msg.as_string())

        print(f"[SUCCESS] Report sent successfully to {len(RECIPIENTS)} recipient(s).")

    except smtplib.SMTPAuthenticationError:
        print("[ERROR] Authentication failed. Make sure you're using a Gmail App Password, not your regular password.")
        print("   Guide: https://myaccount.google.com/apppasswords")
        raise

    except smtplib.SMTPException as e:
        print(f"[ERROR] SMTP error: {e}")
        raise

    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        raise


if __name__ == "__main__":
    send_report()