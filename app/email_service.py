import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from .config import settings

logger = logging.getLogger(__name__)


def send_verification_email(to_email: str, token: str) -> bool:
    verify_url = f"{settings.APP_URL}/verify/{token}"
    subject = "Verify Your Email Address - PJCloud"

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8"></head>
    <body style="font-family:Arial,sans-serif;padding:20px;">
        <div style="max-width:600px;margin:auto;border:1px solid #e0e0e0;border-radius:8px;padding:30px;">
            <h2 style="color:#4338ca;">Welcome to PJCloud!</h2>
            <p>Thank you for registering. Please click the button below to verify your email address:</p>
            <p style="text-align:center;margin:30px 0;">
                <a href="{verify_url}"
                   style="background-color:#4338ca;color:white;padding:12px 32px;text-decoration:none;border-radius:6px;display:inline-block;">
                   Verify Email
                </a>
            </p>
            <p style="color:#666;font-size:12px;">
                Or copy this URL into your browser:<br>
                <code>{verify_url}</code>
            </p>
            <hr style="border:none;border-top:1px solid #eee;">
            <p style="color:#999;font-size:11px;">
                If you did not create an account, please ignore this email.
                This link expires in 24 hours.
            </p>
        </div>
    </body>
    </html>
    """

    if settings.SIMULATE_EMAIL:
        logger.info("=" * 60)
        logger.info(f"📧 [SIMULATED EMAIL] To       : {to_email}")
        logger.info(f"📧 [SIMULATED EMAIL] Subject  : {subject}")
        logger.info(f"📧 [SIMULATED EMAIL] Verify   : {verify_url}")
        logger.info(f"📧 [SIMULATED EMAIL] Token    : {token}")
        logger.info("=" * 60)
        return True

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.FROM_EMAIL
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        if settings.SMTP_USE_TLS:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            server.starttls()
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)

        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

        server.sendmail(settings.FROM_EMAIL, to_email, msg.as_string())
        server.quit()
        logger.info(f"✅ Verification email sent to {to_email}")
        return True

    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending email to {to_email}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error sending email to {to_email}: {e}")
        return False
