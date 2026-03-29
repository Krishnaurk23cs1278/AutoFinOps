from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from pymongo import MongoClient
from passlib.context import CryptContext
import jwt
import os
import datetime
from bson import ObjectId

app = FastAPI(title="User Service", version="1.0.0")

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/autofinops")
client = MongoClient(MONGO_URI)
db = client["autofinops"]
users_col = db["users"]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", "autofinops-secret-key-change-in-prod")
security = HTTPBearer()


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    monthly_budget: float = 10000.0


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UpdateBudgetRequest(BaseModel):
    monthly_budget: float


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(user_id: str, email: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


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
    return {"status": "healthy", "service": "user-service"}


@app.post("/register", status_code=201)
def register(req: RegisterRequest):
    if users_col.find_one({"email": req.email}):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = {
        "name": req.name,
        "email": req.email,
        "password": hash_password(req.password),
        "monthly_budget": req.monthly_budget,
        "created_at": datetime.datetime.utcnow()
    }
    result = users_col.insert_one(user)
    token = create_token(str(result.inserted_id), req.email)

    return {
        "message": "User registered successfully",
        "user_id": str(result.inserted_id),
        "token": token
    }


@app.post("/login")
def login(req: LoginRequest):
    user = users_col.find_one({"email": req.email})
    if not user or not verify_password(req.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(str(user["_id"]), req.email)
    return {
        "message": "Login successful",
        "user_id": str(user["_id"]),
        "name": user["name"],
        "monthly_budget": user["monthly_budget"],
        "token": token
    }


@app.get("/profile")
def get_profile(current_user: dict = Depends(get_current_user)):
    user = users_col.find_one({"email": current_user["email"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "monthly_budget": user["monthly_budget"]
    }


@app.put("/budget")
def update_budget(req: UpdateBudgetRequest, current_user: dict = Depends(get_current_user)):
    users_col.update_one(
        {"email": current_user["email"]},
        {"$set": {"monthly_budget": req.monthly_budget}}
    )
    return {"message": "Budget updated", "monthly_budget": req.monthly_budget}
