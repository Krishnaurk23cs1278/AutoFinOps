from fastapi import FastAPI
from pydantic import BaseModel
from pymongo import MongoClient
import os
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = FastAPI(title="Notification Service", version="1.0.0")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/autofinops")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
EMAIL_ENABLED = os.getenv("EMAIL_ENABLED", "false").lower() == "true"

client = MongoClient(MONGO_URI)
db = client["autofinops"]
notifications_col = db["notifications"]


class NotificationRequest(BaseModel):
    email: str
    name: str
    threshold: int
    percentage_used: float
    total_spent: float
    budget: float


def build_email_html(req: NotificationRequest) -> str:
    color = "#e74c3c" if req.percentage_used >= 100 else (
        "#f39c12" if req.percentage_used >= 80 else "#27ae60"
    )
    status = "OVER BUDGET ⚠️" if req.percentage_used >= 100 else f"{req.threshold}% Budget Used 🔔"

    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: auto; padding: 20px;">
        <div style="background: {color}; color: white; padding: 20px; border-radius: 8px; text-align: center;">
            <h1 style="margin:0;">💰 AutoFinOps Budget Alert</h1>
            <h2 style="margin: 10px 0 0;">{status}</h2>
        </div>
        <div style="background: #f9f9f9; padding: 20px; border-radius: 8px; margin-top: 15px;">
            <p>Hi <strong>{req.name}</strong>,</p>
            <p>You have used <strong style="color:{color};">{req.percentage_used}%</strong> of your monthly budget.</p>
            <table style="width:100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #ddd;">Monthly Budget</td>
                    <td style="padding: 8px; border-bottom: 1px solid #ddd; text-align: right;">
                        <strong>₹{req.budget:,.2f}</strong>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid #ddd;">Amount Spent</td>
                    <td style="padding: 8px; border-bottom: 1px solid #ddd; text-align: right; color:{color};">
                        <strong>₹{req.total_spent:,.2f}</strong>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 8px;">Remaining</td>
                    <td style="padding: 8px; text-align: right; color: #27ae60;">
                        <strong>₹{max(0, req.budget - req.total_spent):,.2f}</strong>
                    </td>
                </tr>
            </table>
            <p style="margin-top: 15px; color: #666;">
                {'Please stop spending for the rest of the month!' if req.percentage_used >= 100 
                else 'Please be mindful of your spending for the rest of the month.'}
            </p>
        </div>
        <p style="text-align: center; color: #aaa; font-size: 12px;">AutoFinOps – AI-Powered Personal Finance</p>
    </body>
    </html>
    """


def send_email(req: NotificationRequest):
    if not EMAIL_ENABLED or not SMTP_USER:
        print(f"[EMAIL SIMULATED] To: {req.email} | {req.percentage_used}% of budget used")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"⚠️ Budget Alert: {req.percentage_used}% Used – AutoFinOps"
    msg["From"] = SMTP_USER
    msg["To"] = req.email
    msg.attach(MIMEText(build_email_html(req), "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, req.email, msg.as_string())
        return True
    except Exception as e:
        print(f"Email failed: {e}")
        return False


@app.get("/health")
def health():
    return {"status": "healthy", "service": "notification-service"}


@app.post("/send")
def send_notification(req: NotificationRequest):
    email_sent = send_email(req)

    notification = {
        "email": req.email,
        "name": req.name,
        "threshold": req.threshold,
        "percentage_used": req.percentage_used,
        "total_spent": req.total_spent,
        "budget": req.budget,
        "email_sent": email_sent,
        "created_at": datetime.datetime.utcnow()
    }
    notifications_col.insert_one(notification)

    return {
        "message": "Notification processed",
        "email_sent": email_sent,
        "simulated": not email_sent
    }


@app.get("/notifications")
def get_notifications(email: str):
    notifs = list(notifications_col.find(
        {"email": email},
        {"_id": 0}
    ).sort("created_at", -1).limit(20))
    return {"notifications": notifs}
