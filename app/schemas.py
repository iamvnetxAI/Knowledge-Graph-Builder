from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum

class EntityType(str, Enum):
    PERSON = "Person"
    ORGANIZATION = "Organization"
    LOCATION = "Location"
    EVENT = "Event"
    CONCEPT = "Concept"

class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

# Base schemas
class NodeBase(BaseModel):
    node_id: str
    label: str
    type: str
    confidence: Optional[float] = None
    source_text: Optional[str] = None
    properties: Optional[Dict[str, Any]] = None

class EdgeBase(BaseModel):
    source_node_id: str
    target_node_id: str
    relationship: str
    confidence: Optional[float] = None
    source_text: Optional[str] = None
    properties: Optional[Dict[str, Any]] = None

# Request schemas
class DocumentUploadResponse(BaseModel):
    document_id: int
    filename: str
    file_type: str
    upload_date: datetime
    file_size: int
    status: str

class ExtractionRequest(BaseModel):
    force_reextract: Optional[bool] = False

# Response schemas
class NodeResponse(BaseModel):
    id: str
    label: str
    type: str
    properties: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class EdgeResponse(BaseModel):
    source: str
    target: str
    relationship: str
    properties: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class GraphMetadata(BaseModel):
    model_config = {"protected_namespaces": ()}
    
    extraction_date: datetime
    model_used: str
    total_nodes: int
    total_edges: int
    version: int

class KnowledgeGraphResponse(BaseModel):
    document_id: int
    version: int
    nodes: List[NodeResponse]
    edges: List[EdgeResponse]
    metadata: GraphMetadata

class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    upload_date: datetime
    file_size: int

    class Config:
        from_attributes = True

class GraphVersionResponse(BaseModel):
    version: int
    extraction_date: datetime
    model_used: str
    status: str
    total_nodes: int
    total_edges: int

    class Config:
        from_attributes = True

class ExtractionStatus(BaseModel):
    document_id: int
    status: str
    progress: Optional[float] = None
    message: Optional[str] = None
    version: Optional[int] = None

# Authentication schemas (optional)
class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class User(BaseModel):
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None