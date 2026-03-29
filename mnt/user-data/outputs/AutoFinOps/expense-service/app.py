from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from pymongo import MongoClient
import jwt
import os
import datetime
import httpx
from bson import ObjectId

app = FastAPI(title="Expense Service", version="1.0.0")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/autofinops")
SECRET_KEY = os.getenv("SECRET_KEY", "autofinops-secret-key-change-in-prod")
AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://ai-classifier-service:8003")
ALERT_SERVICE_URL = os.getenv("ALERT_SERVICE_URL", "http://alert-service:8004")

client = MongoClient(MONGO_URI)
db = client["autofinops"]
expenses_col = db["expenses"]
users_col = db["users"]

security = HTTPBearer()


class ExpenseRequest(BaseModel):
    amount: float
    description: str
    date: str = None  # optional, defaults to today


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    return decode_token(credentials.credentials)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "expense-service"}


@app.post("/add-expense", status_code=201)
async def add_expense(req: ExpenseRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]

    # Call AI Classifier to get category
    category = "Uncategorized"
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.post(
                f"{AI_SERVICE_URL}/classify",
                json={"description": req.description}
            )
            if resp.status_code == 200:
                category = resp.json().get("category", "Uncategorized")
    except Exception:
        pass  # fallback gracefully

    # Build expense document
    expense_date = req.date or datetime.datetime.utcnow().strftime("%Y-%m-%d")
    expense = {
        "user_id": user_id,
        "amount": req.amount,
        "description": req.description,
        "category": category,
        "date": expense_date,
        "created_at": datetime.datetime.utcnow()
    }
    result = expenses_col.insert_one(expense)

    # Trigger budget alert check (fire and forget)
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            await http.post(
                f"{ALERT_SERVICE_URL}/check-budget",
                json={"user_id": user_id}
            )
    except Exception:
        pass

    return {
        "message": "Expense added successfully",
        "expense_id": str(result.inserted_id),
        "category": category,
        "amount": req.amount,
        "description": req.description,
        "date": expense_date
    }


@app.get("/expenses")
def get_expenses(
    month: str = None,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]
    query = {"user_id": user_id}

    if month:  # format: YYYY-MM
        query["date"] = {"$regex": f"^{month}"}

    expenses = list(expenses_col.find(query, {"_id": 0}).sort("date", -1))
    total = sum(e["amount"] for e in expenses)

    return {
        "expenses": expenses,
        "total": total,
        "count": len(expenses)
    }


@app.get("/expenses/summary")
def get_summary(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    current_month = datetime.datetime.utcnow().strftime("%Y-%m")

    expenses = list(expenses_col.find(
        {"user_id": user_id, "date": {"$regex": f"^{current_month}"}},
        {"_id": 0}
    ))

    by_category = {}
    for e in expenses:
        cat = e.get("category", "Uncategorized")
        by_category[cat] = by_category.get(cat, 0) + e["amount"]

    return {
        "month": current_month,
        "total_spent": sum(e["amount"] for e in expenses),
        "by_category": by_category,
        "transaction_count": len(expenses)
    }


@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str, current_user: dict = Depends(get_current_user)):
    result = expenses_col.delete_one({
        "user_id": current_user["user_id"],
        "_id": ObjectId(expense_id)
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense deleted"}
