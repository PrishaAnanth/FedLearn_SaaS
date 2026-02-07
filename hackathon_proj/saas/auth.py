from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from pydantic import BaseModel
from datetime import datetime, timedelta
import jwt
import hashlib
import os

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "demo-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# In-memory user store (demo only)
USERS_DB = {
    "admin@tenant1.com": {
        "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
        "tenant_id": "tenant-1",
        "role": "Admin"
    }
}

# Models
class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    username: str
    tenant_id: str
    role: str
    exp: datetime

# Initialize FastAPI and security
app = FastAPI()
security = HTTPBearer()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_access_token(username: str, tenant_id: str, role: str) -> str:
    payload = {
        "username": username,
        "tenant_id": tenant_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthCredentials = Depends(security)) -> TokenPayload:
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return TokenPayload(**payload)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

@app.post("/login", response_model=TokenResponse)
def login(request: LoginRequest):
    user = USERS_DB.get(request.username)
    if not user or user["password_hash"] != hash_password(request.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    
    token = create_access_token(request.username, user["tenant_id"], user["role"])
    return {"access_token": token, "token_type": "bearer"}

@app.get("/protected")
def protected_route(token: TokenPayload = Depends(verify_token)):
    return {"message": f"Welcome {token.username}", "tenant": token.tenant_id}