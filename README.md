# 💰 AutoFinOps — AI-Powered Personal Finance Microservices Platform

> A production-grade microservices platform with AI expense classification, smart budget alerts, containerization, CI/CD, and Kubernetes deployment.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      CLIENT / BROWSER                    │
└────────────────────────────┬────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────┐
│              API GATEWAY  (Nginx — Port 80)              │
│         Rate Limiting · CORS · Path Routing             │
└──┬──────────┬──────────┬──────────┬──────────┬──────────┘
   │          │          │          │          │
   ▼          ▼          ▼          ▼          ▼
┌──────┐ ┌───────┐ ┌─────────┐ ┌───────┐ ┌──────────────┐
│ User │ │Expense│ │   AI    │ │ Alert │ │Notification  │
│ Svc  │ │  Svc  │ │Classify │ │  Svc  │ │    Svc       │
│:8001 │ │ :8002 │ │  :8003  │ │ :8004 │ │    :8005     │
└──┬───┘ └───┬───┘ └────┬────┘ └───┬───┘ └──────┬───────┘
   │         │          │          │             │
   └─────────┴──────────┴──────────┴─────────────┘
                             │
              ┌──────────────▼──────────────┐
              │       MongoDB :27017         │
              │  users · expenses · alerts  │
              │  budgets · notifications    │
              └─────────────────────────────┘
```

## 🧩 Microservices

| Service | Port | Responsibility |
|---|---|---|
| **User Service** | 8001 | Register, login, JWT auth, budget settings |
| **Expense Service** | 8002 | Add expenses, history, monthly summary |
| **AI Classifier** | 8003 | ML-based expense categorization (TF-IDF + Naive Bayes) |
| **Alert Service** | 8004 | Budget threshold monitoring (50/75/80/90/100%) |
| **Notification Service** | 8005 | Email alerts + notification log |

## ⚙️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10 + FastAPI |
| Database | MongoDB 6.0 |
| AI/ML | scikit-learn (TF-IDF + Multinomial Naive Bayes) |
| API Gateway | Nginx |
| Containers | Docker + Docker Compose |
| Orchestration | Kubernetes (EKS) |
| IaC | Terraform |
| Config Mgmt | Ansible |
| CI/CD | GitHub Actions |
| Auth | JWT (PyJWT) |

---

## 🚀 Quick Start (Local)

### Prerequisites
- Docker & Docker Compose installed
- Git

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/AutoFinOps.git
cd AutoFinOps
```

### 2. Start all services
```bash
docker-compose up --build
```

### 3. Test the API
```bash
# Register a user
curl -X POST http://localhost/api/users/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Arjun","email":"arjun@example.com","password":"pass123","monthly_budget":10000}'

# Login
curl -X POST http://localhost/api/users/login \
  -H "Content-Type: application/json" \
  -d '{"email":"arjun@example.com","password":"pass123"}'

# Add an expense (use token from login)
curl -X POST http://localhost/api/expenses/add-expense \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount":300,"description":"Dominos pizza"}'

# Check budget status
curl http://localhost/api/alerts/budget-status \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 🤖 AI Classifier

Uses **TF-IDF vectorization + Multinomial Naive Bayes** trained on 100+ labeled expense descriptions.

**Supported Categories:**
- 🍔 Food
- 🚕 Travel
- 🛍️ Shopping
- 📄 Bills
- 🎬 Entertainment
- 🏥 Health
- 📚 Education
- 📈 Investment

**Example:**
```
Input:  "Uber ride to airport"
Output: Category = Travel, Confidence = 94.2%
```

---

## 🔔 Budget Alert System

Alerts trigger at **50% → 75% → 80% → 90% → 100%** of monthly budget.
Each threshold fires **only once per month** per user.

---

## ☸️ Kubernetes Deployment

```bash
# Create namespace and apply all manifests
kubectl apply -f kubernetes/secrets-config.yaml
kubectl apply -f kubernetes/mongodb.yaml
kubectl apply -f kubernetes/microservices.yaml
kubectl apply -f kubernetes/hpa-ingress.yaml

# Check status
kubectl get pods -n autofinops
kubectl get services -n autofinops

# View logs
kubectl logs -f deployment/expense-service -n autofinops
```

---

## 🏗️ Infrastructure (Terraform)

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

Then update kubeconfig:
```bash
aws eks update-kubeconfig --region ap-south-1 --name autofinops-cluster
```

---

## 🔧 Server Config (Ansible)

```bash
cd ansible
# Edit inventory.ini with your server IP
ansible-playbook -i inventory.ini setup.yml
```

Installs: Docker, Docker Compose, Python 3, kubectl, AWS CLI, Node Exporter.

---

## 🔁 CI/CD Pipeline

Push to `main` → Tests run → Docker images built & pushed → Deployed to EKS.

**Required GitHub Secrets:**
| Secret | Value |
|---|---|
| `DOCKERHUB_USERNAME` | Your DockerHub username |
| `DOCKERHUB_TOKEN` | DockerHub access token |
| `KUBECONFIG` | Base64-encoded kubeconfig |

---

## 📁 Project Structure

```
AutoFinOps/
├── user-service/          # Auth & user management
├── expense-service/       # Expense CRUD
├── ai-classifier-service/ # ML categorization engine
├── alert-service/         # Budget threshold alerts
├── notification-service/  # Email notifications
├── nginx/                 # API Gateway config
├── kubernetes/            # K8s manifests
│   ├── mongodb.yaml
│   ├── secrets-config.yaml
│   ├── microservices.yaml
│   └── hpa-ingress.yaml
├── terraform/             # AWS EKS infrastructure
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── ansible/               # Server configuration
│   ├── setup.yml
│   └── inventory.ini
├── .github/workflows/
│   └── deploy.yml         # CI/CD pipeline
└── docker-compose.yml     # Local dev stack
```

---

## 📊 API Reference

### User Service (`/api/users/`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/register` | ❌ | Register new user |
| POST | `/login` | ❌ | Login & get JWT |
| GET | `/profile` | ✅ | Get user profile |
| PUT | `/budget` | ✅ | Update monthly budget |

### Expense Service (`/api/expenses/`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/add-expense` | ✅ | Add expense (auto-classified) |
| GET | `/expenses` | ✅ | Get expense history |
| GET | `/expenses/summary` | ✅ | Monthly summary by category |
| DELETE | `/expenses/{id}` | ✅ | Delete expense |

### AI Classifier (`/api/ai/`)
| Method | Endpoint | Description |
|---|---|---|
| POST | `/classify` | Classify single description |
| POST | `/batch-classify` | Classify multiple items |
| POST | `/retrain` | Retrain the model |
| GET | `/categories` | List all categories |

### Alert Service (`/api/alerts/`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/budget-status` | ✅ | Current budget usage |
| GET | `/alerts` | ✅ | Alert history this month |

---

## 👨‍💻 Built With
- FastAPI · MongoDB · scikit-learn · Docker · Kubernetes · Terraform · Ansible · GitHub Actions
