from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
import uuid

@dataclass
class TenantMetadata:
    """Metadata for a tenant - no actual data storage"""
    tenant_id: str
    name: str
    created_at: datetime
    owner: str
    is_active: bool = True


@dataclass
class TenantResources:
    """Resources owned by a tenant"""
    tenant_id: str
    training_client_id: str
    model_update_ids: List[str]


class TenantManager:
    """Strict tenant management with hard isolation"""
    
    def __init__(self):
        self._tenants: Dict[str, TenantMetadata] = {}
        self._resources: Dict[str, TenantResources] = {}
    
    def create_tenant(self, name: str, owner: str) -> str:
        """Create a new tenant with unique ID"""
        tenant_id = str(uuid.uuid4())
        
        # Create tenant metadata
        self._tenants[tenant_id] = TenantMetadata(
            tenant_id=tenant_id,
            name=name,
            created_at=datetime.now(),
            owner=owner
        )
        
        # Allocate tenant resources
        self._resources[tenant_id] = TenantResources(
            tenant_id=tenant_id,
            training_client_id=f"client_{tenant_id}",
            model_update_ids=[]
        )
        
        return tenant_id
    
    def list_tenants(self) -> List[TenantMetadata]:
        """List all active tenants"""
        return [t for t in self._tenants.values() if t.is_active]
    
    def get_tenant(self, tenant_id: str) -> Optional[TenantMetadata]:
        """Get tenant metadata with isolation check"""
        if tenant_id not in self._tenants:
            raise ValueError(f"Tenant {tenant_id} not found")
        return self._tenants[tenant_id]
    
    def get_training_client(self, tenant_id: str) -> str:
        """Get tenant's exclusive training client"""
        self._validate_tenant(tenant_id)
        return self._resources[tenant_id].training_client_id
    
    def add_model_update(self, tenant_id: str, update_id: str) -> None:
        """Add model update to tenant's exclusive list"""
        self._validate_tenant(tenant_id)
        self._resources[tenant_id].model_update_ids.append(update_id)
    
    def get_model_updates(self, tenant_id: str) -> List[str]:
        """Get tenant's exclusive model updates"""
        self._validate_tenant(tenant_id)
        return self._resources[tenant_id].model_update_ids.copy()
    
    def _validate_tenant(self, tenant_id: str) -> None:
        """Enforce hard isolation - verify tenant exists and is active"""
        if tenant_id not in self._tenants:
            raise ValueError(f"Tenant {tenant_id} does not exist")
        if not self._tenants[tenant_id].is_active:
            raise ValueError(f"Tenant {tenant_id} is inactive")
    
    def deactivate_tenant(self, tenant_id: str) -> None:
        """Deactivate tenant (soft delete)"""
        self._validate_tenant(tenant_id)
        self._tenants[tenant_id].is_active = False