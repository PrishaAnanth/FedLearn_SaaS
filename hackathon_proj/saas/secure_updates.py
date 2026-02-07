from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid
from auth import verify_token, TokenPayload
from tenant_manager import TenantManager

# filepath: c:\Users\Priyanga\OneDrive\Desktop\hackathon_proj\saas\secure_updates.py


app = FastAPI()
tenant_manager = TenantManager()


class ModelUpdate(BaseModel):
    """Opaque model update object - treated as blob"""
    update_id: str
    tenant_id: str
    timestamp: datetime
    data: dict  # Opaque payload - not inspected by this module


class UpdateSubmission(BaseModel):
    """Request to submit a model update"""
    data: dict  # Tenant's opaque update data


class UpdateResponse(BaseModel):
    """Response after successful update submission"""
    update_id: str
    status: str
    message: str


@app.post("/submit-update", response_model=UpdateResponse)
def submit_update(
    submission: UpdateSubmission,
    token: TokenPayload = Depends(verify_token)
) -> UpdateResponse:
    """
    Submit a model update authenticated by tenant token.
    Validates tenant and stores update in tenant's exclusive list.
    """
    tenant_id = token.tenant_id
    
    try:
        # Validate tenant exists and is active
        tenant_manager.get_tenant(tenant_id)
        
        # Generate unique update ID
        update_id = str(uuid.uuid4())
        
        # Store update (opaque data treated as blob)
        tenant_manager.add_model_update(tenant_id, update_id)
        
        return UpdateResponse(
            update_id=update_id,
            status="accepted",
            message=f"Update {update_id} received for tenant {tenant_id}"
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@app.get("/updates")
def get_updates(token: TokenPayload = Depends(verify_token)) -> dict:
    """
    Retrieve all model updates for the authenticated tenant.
    Hard isolation ensures tenants only access their own updates.
    """
    tenant_id = token.tenant_id
    
    try:
        updates = tenant_manager.get_model_updates(tenant_id)
        return {
            "tenant_id": tenant_id,
            "update_count": len(updates),
            "update_ids": updates
        }
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@app.post("/validate-update")
def validate_update_access(
    update_id: str,
    token: TokenPayload = Depends(verify_token)
) -> dict:
    """
    Verify that a specific update belongs to the authenticated tenant.
    Returns 403 if tenant tries to access another tenant's update.
    """
    tenant_id = token.tenant_id
    
    try:
        # Get tenant's updates
        updates = tenant_manager.get_model_updates(tenant_id)
        
        # Check if update belongs to this tenant
        if update_id not in updates:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Update not found or access denied"
            )
        
        return {
            "update_id": update_id,
            "tenant_id": tenant_id,
            "access": "granted"
        }
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )