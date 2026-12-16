import asyncio
import logging
import smtplib
from email.header import Header
from email.mime.text import MIMEText
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:

    @staticmethod
    def _send_email_sync(to_email: str, subject: str, html_body: str):
        msg = MIMEText(html_body, "html", "utf-8")
        msg["Subject"] = Header(subject, "utf-8")
        msg["From"] = settings.MAIL_USERNAME
        msg["To"] = to_email.strip()

        # Try SMTPS (465) first since port 587 is blocked/throttled on many networks; fall back to 587 STARTTLS
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
                server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
                server.send_message(msg)
        except Exception as ssl_err:
            logger.warning("SMTP_SSL 465 failed (%s), falling back to STARTTLS 587", ssl_err)
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
                server.send_message(msg)

    @staticmethod
    async def send_shortlist_email(
        email: str,
        name: str,
        job_title: str
    ):
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }}
        .header {{ background: linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%); padding: 35px 30px; text-align: center; color: #ffffff; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px; }}
        .header p {{ margin: 6px 0 0 0; opacity: 0.9; font-size: 13px; font-weight: 500; }}
        .content {{ padding: 35px 30px; color: #334155; line-height: 1.6; }}
        .badge {{ display: inline-block; background: #dcfce7; color: #15803d; padding: 6px 14px; border-radius: 50px; font-weight: 700; font-size: 12px; margin-bottom: 15px; border: 1px solid #bbf7d0; }}
        .job-card {{ background: #f1f5f9; border-left: 4px solid #4f46e5; padding: 18px 20px; border-radius: 12px; margin: 20px 0; }}
        .footer {{ background: #f8fafc; padding: 20px 30px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>HireMind AI — Recruitment</h1>
            <p>Autonomous Talent Acquisition Engine</p>
        </div>
        <div class="content">
            <div class="badge">🎉 APPLICATION SHORTLISTED</div>
            <h2 style="margin:0 0 12px 0; color: #0f172a; font-size: 20px;">Congratulations, {name}! 👋</h2>
            <p style="margin: 0 0 15px 0; font-size: 14px;">Our talent acquisition team and AI screening engine have reviewed your credentials and experience.</p>
            
            <div class="job-card">
                <div style="font-size: 11px; text-transform: uppercase; font-weight: 800; color: #64748b; letter-spacing: 0.5px;">Target Position</div>
                <div style="font-size: 16px; font-weight: 800; color: #1e293b; margin-top: 4px;">{job_title}</div>
            </div>

            <p style="font-size: 14px;">You have been officially <strong>shortlisted</strong> for this role. Our recruitment team will be scheduling your AI technical interview session shortly.</p>
            <p style="font-size: 13px; color: #64748b; margin-top: 25px;">Best regards,<br><strong style="color: #334155;">HireMind AI HR Team</strong></p>
        </div>
        <div class="footer">
            © 2026 HireMind AI Platform. All rights reserved.
        </div>
    </div>
</body>
</html>
"""
        try:
            await asyncio.to_thread(EmailService._send_email_sync, email, f"🎉 You have been shortlisted for {job_title}", html_body)
            print(f"HTML Shortlist Email sent successfully to {email}")
        except Exception as e:
            print(f"Failed to send shortlist email to {email}: {e}")

    @staticmethod
    async def send_rejection_email(
        email: str,
        name: str,
        job_title: str
    ):
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }}
        .header {{ background: #1e293b; padding: 30px; text-align: center; color: #ffffff; }}
        .content {{ padding: 35px 30px; color: #334155; line-height: 1.6; }}
        .footer {{ background: #f8fafc; padding: 20px 30px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 style="margin:0; font-size: 22px;">HireMind AI</h1>
        </div>
        <div class="content">
            <p style="font-size: 14px;">Hello {name},</p>
            <p style="font-size: 14px;">Thank you for your interest in the <strong>{job_title}</strong> position at our organization.</p>
            <p style="font-size: 14px;">After careful review of all applicants, we have decided to move forward with candidates whose qualifications more closely match our current requirements.</p>
            <p style="font-size: 14px;">We wish you the very best in your job search.</p>
            <p style="font-size: 13px; color: #64748b; margin-top: 25px;">Regards,<br><strong>HireMind AI Recruitment Team</strong></p>
        </div>
        <div class="footer">
            © 2026 HireMind AI Platform. All rights reserved.
        </div>
    </div>
</body>
</html>
"""
        try:
            await asyncio.to_thread(EmailService._send_email_sync, email, f"Application Update — {job_title}", html_body)
            logger.info("HTML Rejection Email sent to %s", email)
            return True
        except Exception as e:
            logger.exception("Failed to send rejection email to %s: %s", email, e)
            return False

    @staticmethod
    async def send_interview_email(
        email: str,
        subject: str,
        html_body: str
    ):
        try:
            await asyncio.to_thread(EmailService._send_email_sync, email, subject, html_body)
            print(f"HTML Interview Email sent successfully to {email}")
        except Exception as e:
            print(f"Failed to send interview email to {email}: {e}")

    @staticmethod
    async def send_company_approval_email(
        email: str,
        company_name: str
    ):
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }}
        .header {{ background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 35px 30px; text-align: center; color: #ffffff; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: 800; }}
        .content {{ padding: 35px 30px; color: #334155; line-height: 1.6; }}
        .btn {{ display: inline-block; background: #10b981; color: #ffffff !important; font-weight: 800; padding: 14px 28px; border-radius: 12px; text-decoration: none; font-size: 14px; margin-top: 15px; }}
        .footer {{ background: #f8fafc; padding: 20px 30px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>HireMind AI — Company Approved</h1>
            <p>GST Verification Successful</p>
        </div>
        <div class="content">
            <h2 style="margin:0 0 12px 0; color: #0f172a; font-size: 20px;">Congratulations, {company_name}! 🎉</h2>
            <p style="font-size: 14px;">We are pleased to inform you that your company registration and GST number have been verified and <strong>APPROVED</strong> by the HireMind Super Admin.</p>
            <p style="font-size: 14px;">Your account is now fully active. You can log in to your employer portal to start creating job postings and evaluating candidates with AI.</p>
            <div style="text-align: center; margin: 25px 0;">
                <a href="{settings.FRONTEND_URL}/login" class="btn">Log In to Employer Dashboard</a>
            </div>
            <p style="font-size: 13px; color: #64748b;">Best regards,<br><strong>HireMind Admin Verification Team</strong></p>
        </div>
        <div class="footer">
            © 2026 HireMind AI Platform. All rights reserved.
        </div>
    </div>
</body>
</html>
"""
        try:
            await asyncio.to_thread(EmailService._send_email_sync, email, f"🎉 Company Approved — Welcome to HireMind AI ({company_name})", html_body)
            print(f"Company approval email sent to {email}")
        except Exception as e:
            print(f"Failed to send company approval email to {email}: {e}")

    @staticmethod
    async def send_round2_shortlist_email(
        email: str,
        name: str,
        job_title: str,
        date_str: str,
        time_str: str,
        venue: str,
    ):
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }}
        .header {{ background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 35px 30px; text-align: center; color: #ffffff; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: 800; }}
        .content {{ padding: 35px 30px; color: #334155; line-height: 1.6; }}
        .badge {{ display: inline-block; background: #dcfce7; color: #15803d; padding: 6px 14px; border-radius: 50px; font-weight: 700; font-size: 12px; margin-bottom: 15px; border: 1px solid #bbf7d0; }}
        .details-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-left: 4px solid #10b981; border-radius: 12px; padding: 20px; margin: 20px 0; }}
        .row {{ margin: 8px 0; font-size: 14px; }}
        .footer {{ background: #f8fafc; padding: 20px 30px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>HireMind AI — Round 2 Invitation</h1>
            <p>Technical Evaluation Passed</p>
        </div>
        <div class="content">
            <div class="badge">SHORTLISTED FOR ROUND 2</div>
            <h2 style="margin:0 0 12px 0; color: #0f172a; font-size: 20px;">Congratulations, {name}!</h2>
            <p style="font-size: 14px;">We are pleased to inform you that you have cleared Round 1 and have been <strong>shortlisted for Round 2</strong> for the <strong>{job_title}</strong> position.</p>
            <div class="details-box">
                <div class="row"><strong>Position:</strong> {job_title}</div>
                <div class="row"><strong>Round 2 Date:</strong> {date_str}</div>
                <div class="row"><strong>Round 2 Time:</strong> {time_str}</div>
                <div class="row"><strong>Venue / Link:</strong> {venue}</div>
            </div>
            <p style="font-size: 13px; color: #64748b; margin-top: 20px;">Please be available 10 minutes prior to the scheduled time. Best of luck!<br><br>Regards,<br><strong>HireMind AI HR Team</strong></p>
        </div>
        <div class="footer">
            © 2026 HireMind AI Platform. All rights reserved.
        </div>
    </div>
</body>
</html>
"""
        try:
            await asyncio.to_thread(
                EmailService._send_email_sync,
                email,
                f"Shortlisted for Round 2 — {job_title} ({date_str} at {time_str})",
                html_body,
            )
            logger.info("Round 2 shortlist email sent to %s", email)
            return True
        except Exception as e:
            logger.exception("Failed to send Round 2 email to %s: %s", email, e)
            return False

    @staticmethod
    async def send_reexam_email(
        email: str,
        name: str,
        job_title: str,
        interview_code: str,
        password: str,
    ):
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8fafc; margin: 0; padding: 0; }}
        .container {{ max-width: 600px; margin: 30px auto; background: #ffffff; border-radius: 20px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.08); border: 1px solid #e2e8f0; }}
        .header {{ background: linear-gradient(135deg, #4f46e5 0%, #2563eb 100%); padding: 35px 30px; text-align: center; color: #ffffff; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: 800; }}
        .content {{ padding: 35px 30px; color: #334155; line-height: 1.6; }}
        .creds-box {{ background: #0f172a; border-radius: 16px; padding: 20px; color: #ffffff; margin: 20px 0; text-align: center; }}
        .cred-val {{ font-family: monospace; font-size: 18px; font-weight: bold; background: #1e293b; padding: 6px 14px; border-radius: 8px; display: inline-block; margin-top: 4px; }}
        .btn {{ display: block; width: 80%; margin: 20px auto 10px auto; background: #4f46e5; color: #ffffff !important; text-decoration: none; font-weight: 800; font-size: 14px; padding: 14px 20px; border-radius: 12px; text-align: center; }}
        .footer {{ background: #f8fafc; padding: 20px 30px; text-align: center; font-size: 12px; color: #94a3b8; border-top: 1px solid #e2e8f0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>HireMind AI — Re-Exam Access Granted</h1>
            <p>{job_title}</p>
        </div>
        <div class="content">
            <h2 style="margin:0 0 12px 0; color: #0f172a; font-size: 20px;">Hello {name},</h2>
            <p style="font-size: 14px;">The HR team has granted you another opportunity to take your proctored technical assessment for <strong>{job_title}</strong>.</p>
            <p style="font-size: 13px; color: #dc2626; font-weight: 600;">Please ensure you are alone in front of the webcam, keep your eyes on the screen, and do not switch browser tabs.</p>
            <div class="creds-box">
                <div style="margin-bottom: 10px;"><span style="font-size: 12px; color: #cbd5e1;">Interview Code:</span><br><span class="cred-val" style="color: #34d399;">{interview_code}</span></div>
                <div><span style="font-size: 12px; color: #cbd5e1;">Candidate Password:</span><br><span class="cred-val" style="color: #818cf8;">{password}</span></div>
            </div>
            <a href="{settings.FRONTEND_URL}/interview/login" class="btn">Launch Candidate Interview Portal →</a>
        </div>
        <div class="footer">
            © 2026 HireMind AI Platform. All rights reserved.
        </div>
    </div>
</body>
</html>
"""
        try:
            await asyncio.to_thread(
                EmailService._send_email_sync,
                email,
                f"Re-Exam Enabled — {job_title} Assessment",
                html_body,
            )
            logger.info("Re-exam email sent to %s", email)
            return True
        except Exception as e:
            logger.exception("Failed to send re-exam email to %s: %s", email, e)
            return False