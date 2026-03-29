from fastapi import FastAPI
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import pickle
import os

app = FastAPI(title="AI Classifier Service", version="1.0.0")

MODEL_PATH = "expense_classifier.pkl"

# ─── Training Data ────────────────────────────────────────────────────────────
TRAINING_DATA = [
    # Food
    ("dominos pizza", "Food"), ("burger king", "Food"), ("mcdonalds", "Food"),
    ("swiggy order", "Food"), ("zomato delivery", "Food"), ("restaurant bill", "Food"),
    ("grocery store", "Food"), ("big basket", "Food"), ("milk bread eggs", "Food"),
    ("kfc chicken", "Food"), ("pizza hut", "Food"), ("subway sandwich", "Food"),
    ("coffee starbucks", "Food"), ("cafe coffee day", "Food"), ("snacks chips", "Food"),

    # Travel
    ("uber ride", "Travel"), ("ola cab", "Travel"), ("rapido bike", "Travel"),
    ("petrol fuel", "Travel"), ("metro card recharge", "Travel"), ("bus ticket", "Travel"),
    ("train ticket", "Travel"), ("irctc booking", "Travel"), ("flight ticket", "Travel"),
    ("makemytrip", "Travel"), ("goibibo flight", "Travel"), ("toll charge", "Travel"),
    ("auto rickshaw", "Travel"), ("taxi fare", "Travel"),

    # Shopping
    ("amazon order", "Shopping"), ("flipkart purchase", "Shopping"), ("myntra clothes", "Shopping"),
    ("meesho order", "Shopping"), ("clothing shopping", "Shopping"), ("shoes purchase", "Shopping"),
    ("electronics gadget", "Shopping"), ("mobile phone", "Shopping"), ("laptop bag", "Shopping"),
    ("ajio fashion", "Shopping"), ("nykaa beauty", "Shopping"), ("watch jewellery", "Shopping"),

    # Bills
    ("electricity bill", "Bills"), ("water bill", "Bills"), ("wifi internet bill", "Bills"),
    ("phone recharge", "Bills"), ("gas cylinder", "Bills"), ("insurance premium", "Bills"),
    ("jio recharge", "Bills"), ("airtel bill", "Bills"), ("broadband bill", "Bills"),
    ("rent payment", "Bills"), ("maintenance charges", "Bills"), ("emi loan", "Bills"),

    # Entertainment
    ("netflix subscription", "Entertainment"), ("amazon prime", "Entertainment"),
    ("hotstar subscription", "Entertainment"), ("spotify music", "Entertainment"),
    ("movie ticket", "Entertainment"), ("pvr cinemas", "Entertainment"),
    ("inox movie", "Entertainment"), ("concert ticket", "Entertainment"),
    ("gaming purchase", "Entertainment"), ("youtube premium", "Entertainment"),
    ("book purchase", "Entertainment"), ("kindle ebook", "Entertainment"),

    # Health
    ("medicine pharmacy", "Health"), ("apollo pharmacy", "Health"), ("doctor consultation", "Health"),
    ("hospital bill", "Health"), ("lab test", "Health"), ("gym membership", "Health"),
    ("yoga class", "Health"), ("health checkup", "Health"), ("dental clinic", "Health"),
    ("eye clinic", "Health"), ("medplus pharmacy", "Health"),

    # Education
    ("course udemy", "Education"), ("college fees", "Education"), ("tuition fees", "Education"),
    ("books stationery", "Education"), ("online class", "Education"), ("coaching fees", "Education"),
    ("school fees", "Education"), ("certification exam", "Education"),

    # Savings & Investment
    ("mutual fund", "Investment"), ("sip investment", "Investment"), ("stock purchase", "Investment"),
    ("fd deposit", "Investment"), ("ppf deposit", "Investment"), ("gold purchase", "Investment"),
]

texts = [item[0] for item in TRAINING_DATA]
labels = [item[1] for item in TRAINING_DATA]


def train_model():
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
        ("clf", MultinomialNB(alpha=0.5))
    ])
    pipeline.fit(texts, labels)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(pipeline, f)
    print("✅ Model trained and saved.")
    return pipeline


def load_model():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    return train_model()


# Load model at startup
model = load_model()
CATEGORIES = list(set(labels))


class ClassifyRequest(BaseModel):
    description: str


class TrainResponse(BaseModel):
    message: str
    categories: list


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ai-classifier-service"}


@app.post("/classify")
def classify_expense(req: ClassifyRequest):
    if not req.description.strip():
        return {"category": "Uncategorized", "confidence": 0.0}

    prediction = model.predict([req.description])[0]
    probabilities = model.predict_proba([req.description])[0]
    confidence = round(float(max(probabilities)) * 100, 2)

    return {
        "description": req.description,
        "category": prediction,
        "confidence": confidence,
        "all_categories": CATEGORIES
    }


@app.post("/retrain")
def retrain_model():
    global model
    model = train_model()
    return {"message": "Model retrained successfully", "categories": CATEGORIES}


@app.get("/categories")
def get_categories():
    return {"categories": CATEGORIES, "total": len(CATEGORIES)}


@app.post("/batch-classify")
def batch_classify(items: list[ClassifyRequest]):
    results = []
    for item in items:
        pred = model.predict([item.description])[0]
        probs = model.predict_proba([item.description])[0]
        results.append({
            "description": item.description,
            "category": pred,
            "confidence": round(float(max(probs)) * 100, 2)
        })
    return {"results": results}
