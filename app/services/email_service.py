import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    async def send_otp_email(to_email: str, otp_code: str) -> bool:
        """Send OTP verification email"""
        try:
            msg = MIMEMultipart()
            msg['From'] = settings.EMAIL_FROM
            msg['To'] = to_email
            msg['Subject'] = f"Your OTP for {settings.APP_NAME}"

            body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2>Welcome to {settings.APP_NAME}!</h2>
                    <p>Your One-Time Password (OTP) for account verification is:</p>
                    <h1 style="color: #4F46E5; letter-spacing: 5px;">{otp_code}</h1>
                    <p>This OTP will expire in 10 minutes.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </body>
            </html>
            """

            msg.attach(MIMEText(body, 'html'))

            # For development, just log the OTP
            if settings.DEBUG:
                logger.info(f"OTP for {to_email}: {otp_code}")
                return True

            # Production email sending
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)

            return True

        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
