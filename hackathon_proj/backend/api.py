from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import joblib
from datetime import datetime

app = FastAPI(title="Federated SaaS Dashboard API")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Mock global model
MODEL = None

# Initialize on startup
@app.on_event("startup")
async def load_model():
    global MODEL
    try:
        MODEL = joblib.load("model.pkl")
    except:
        MODEL = {"type": "RandomForest", "status": "mock"}

# Request/Response Models
class KPI(BaseModel):
    metric: str
    value: float
    timestamp: datetime

class Tenant(BaseModel):
    id: str
    name: str
    status: str

class Round(BaseModel):
    round_number: int
    selected_tenants: List[str]
    skipped_tenants: List[str]
    improvement_metrics: Dict[str, float]

class Participation(BaseModel):
    tenant_id: str
    frequency: int
    last_participated: datetime

# Token validation
def verify_token(credentials: HTTPAuthCredentials = Depends(security)):
    token = credentials.credentials
    if not token or token == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    return token

# Protected Endpoints
@app.get("/dashboard", dependencies=[Depends(verify_token)])
async def get_dashboard() -> Dict[str, List[KPI]]:
    return {
        "kpis": [
            {"metric": "accuracy", "value": 0.92, "timestamp": datetime.now()},
            {"metric": "f1_score", "value": 0.89, "timestamp": datetime.now()},
        ]
    }

@app.get("/tenants", dependencies=[Depends(verify_token)])
async def get_tenants() -> Dict[str, List[Tenant]]:
    return {
        "tenants": [
            {"id": "tenant_1", "name": "Org A", "status": "active"},
            {"id": "tenant_2", "name": "Org B", "status": "active"},
        ]
    }

@app.get("/models", dependencies=[Depends(verify_token)])
async def get_models() -> Dict[str, Any]:
    return {
        "model": MODEL,
        "version": "1.0",
        "training_date": "2024-01-01"
    }

@app.get("/explainability", dependencies=[Depends(verify_token)])
async def get_explainability() -> Dict[str, Any]:
    return {
        "feature_importance": {
            "feature_1": 0.45,
            "feature_2": 0.30,
            "feature_3": 0.25,
        },
        "shap_values": []
    }

# Federated Learning Analytics
@app.get("/analytics/rounds", dependencies=[Depends(verify_token)])
async def get_analytics_rounds() -> Dict[str, List[Round]]:
    return {
        "rounds": [
            {
                "round_number": 1,
                "selected_tenants": ["tenant_1", "tenant_2", "tenant_3"],
                "skipped_tenants": ["tenant_4"],
                "improvement_metrics": {"accuracy_gain": 0.03, "loss_reduction": 0.05},
            },
            {
                "round_number": 2,
                "selected_tenants": ["tenant_1", "tenant_2", "tenant_4"],
                "skipped_tenants": ["tenant_3"],
                "improvement_metrics": {"accuracy_gain": 0.02, "loss_reduction": 0.03},
            },
        ]
    }

@app.get("/analytics/participation", dependencies=[Depends(verify_token)])
async def get_analytics_participation() -> Dict[str, List[Participation]]:
    return {
        "participation": [
            {"tenant_id": "tenant_1", "frequency": 5, "last_participated": datetime.now()},
            {"tenant_id": "tenant_2", "frequency": 4, "last_participated": datetime.now()},
            {"tenant_id": "tenant_3", "frequency": 3, "last_participated": datetime.now()},
            {"tenant_id": "tenant_4", "frequency": 2, "last_participated": datetime.now()},
        ]
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}