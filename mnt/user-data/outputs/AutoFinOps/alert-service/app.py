from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from pymongo import MongoClient
import jwt
import os
import datetime
import httpx

app = FastAPI(title="Alert Service", version="1.0.0")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/autofinops")
SECRET_KEY = os.getenv("SECRET_KEY", "autofinops-secret-key-change-in-prod")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8005")

client = MongoClient(MONGO_URI)
db = client["autofinops"]
users_col = db["users"]
expenses_col = db["expenses"]
alerts_col = db["alerts"]

security = HTTPBearer()

ALERT_THRESHOLDS = [50, 75, 80, 90, 100]  # percentages


class BudgetCheckRequest(BaseModel):
    user_id: str


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    return decode_token(credentials.credentials)


def get_monthly_total(user_id: str) -> float:
    current_month = datetime.datetime.utcnow().strftime("%Y-%m")
    expenses = list(expenses_col.find({
        "user_id": user_id,
        "date": {"$regex": f"^{current_month}"}
    }))
    return sum(e["amount"] for e in expenses)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "alert-service"}


@app.post("/check-budget")
async def check_budget(req: BudgetCheckRequest):
    user = users_col.find_one({"_id": __import__('bson').ObjectId(req.user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    budget = user.get("monthly_budget", 10000)
    total_spent = get_monthly_total(req.user_id)
    percentage_used = (total_spent / budget) * 100 if budget > 0 else 0
    current_month = datetime.datetime.utcnow().strftime("%Y-%m")

    triggered_alerts = []

    for threshold in ALERT_THRESHOLDS:
        if percentage_used >= threshold:
            # Check if this alert was already sent this month
            existing = alerts_col.find_one({
                "user_id": req.user_id,
                "threshold": threshold,
                "month": current_month
            })
            if not existing:
                alert = {
                    "user_id": req.user_id,
                    "email": user["email"],
                    "name": user["name"],
                    "threshold": threshold,
                    "percentage_used": round(percentage_used, 2),
                    "total_spent": total_spent,
                    "budget": budget,
                    "month": current_month,
                    "created_at": datetime.datetime.utcnow()
                }
                alerts_col.insert_one(alert)
                triggered_alerts.append(threshold)

                # Notify
                try:
                    async with httpx.AsyncClient(timeout=5.0) as http:
                        await http.post(
                            f"{NOTIFICATION_SERVICE_URL}/send",
                            json={
                                "email": user["email"],
                                "name": user["name"],
                                "threshold": threshold,
                                "percentage_used": round(percentage_used, 2),
                                "total_spent": total_spent,
                                "budget": budget
                            }
                        )
                except Exception:
                    pass

    return {
        "user_id": req.user_id,
        "budget": budget,
        "total_spent": total_spent,
        "percentage_used": round(percentage_used, 2),
        "triggered_alerts": triggered_alerts,
        "status": "over_budget" if percentage_used >= 100 else (
            "warning" if percentage_used >= 80 else "ok"
        )
    }


@app.get("/alerts")
def get_alerts(current_user: dict = Depends(get_current_user)):
    current_month = datetime.datetime.utcnow().strftime("%Y-%m")
    alerts = list(alerts_col.find(
        {"user_id": current_user["user_id"], "month": current_month},
        {"_id": 0}
    ).sort("created_at", -1))
    return {"alerts": alerts, "count": len(alerts)}


@app.get("/budget-status")
def budget_status(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    user = users_col.find_one({"_id": __import__('bson').ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    budget = user.get("monthly_budget", 10000)
    total_spent = get_monthly_total(user_id)
    percentage_used = (total_spent / budget) * 100 if budget > 0 else 0
    remaining = max(0, budget - total_spent)

    return {
        "budget": budget,
        "total_spent": total_spent,
        "remaining": remaining,
        "percentage_used": round(percentage_used, 2),
        "status": "over_budget" if percentage_used >= 100 else (
            "warning" if percentage_used >= 80 else "ok"
        )
    }
