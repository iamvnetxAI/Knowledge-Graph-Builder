import os
import shutil
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.connection import get_db
from app.models.database import Document, GraphVersion, Node, Edge
from app.schemas import (
    DocumentUploadResponse, KnowledgeGraphResponse, DocumentResponse,
    GraphVersionResponse, ExtractionStatus, NodeResponse, EdgeResponse, GraphMetadata
)
from app.services.document_processor import DocumentProcessor
from app.services.ai_service import AIService
from app.config import settings

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a document for knowledge graph extraction"""
    
    # Validate file
    DocumentProcessor.validate_file(file, settings.max_file_size)
    
    # Determine file type
    file_type = DocumentProcessor.get_file_type(file.filename, file.content_type)
    
    # Create unique filename
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(settings.upload_dir, filename)
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
            file_size = len(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # Extract text content
    try:
        text_content = await DocumentProcessor.extract_text(file_path, file_type)
    except Exception as e:
        # Clean up file if text extraction fails
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to extract text: {str(e)}")
    
    # Create document record
    document = Document(
        filename=file.filename,
        file_type=file_type,
        file_path=file_path,
        text_content=text_content,
        file_size=file_size
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Start background extraction
    background_tasks.add_task(extract_knowledge_graph_task, document.id, db)
    
    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.filename,
        file_type=document.file_type,
        upload_date=document.upload_date,
        file_size=document.file_size,
        status="uploaded"
    )

@router.post("/{document_id}/extract")
async def extract_knowledge_graph(
    document_id: int,
    background_tasks: BackgroundTasks,
    force_reextract: bool = False,
    db: Session = Depends(get_db)
):
    """Extract or re-extract knowledge graph from document"""
    
    # Get document
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check if extraction already exists and not forcing re-extraction
    if not force_reextract:
        existing_version = db.query(GraphVersion).filter(
            GraphVersion.document_id == document_id,
            GraphVersion.status == "completed"
        ).first()
        if existing_version:
            return {"message": "Graph already extracted", "version": existing_version.version}
    
    # Start background extraction
    background_tasks.add_task(extract_knowledge_graph_task, document_id, db)
    
    return {"message": "Extraction started", "document_id": document_id}

@router.get("/{document_id}/graph", response_model=KnowledgeGraphResponse)
async def get_knowledge_graph(
    document_id: int,
    version: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get knowledge graph for a document"""
    
    # Get document
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get specific version or latest
    query = db.query(GraphVersion).filter(GraphVersion.document_id == document_id)
    if version:
        graph_version = query.filter(GraphVersion.version == version).first()
    else:
        graph_version = query.filter(GraphVersion.status == "completed").order_by(desc(GraphVersion.version)).first()
    
    if not graph_version:
        raise HTTPException(status_code=404, detail="No completed graph found")
    
    # Get nodes and edges
    nodes = db.query(Node).filter(Node.graph_version_id == graph_version.id).all()
    edges = db.query(Edge).filter(Edge.graph_version_id == graph_version.id).all()
    
    # Convert to response format
    node_responses = []
    for node in nodes:
        properties = node.properties or {}
        if node.confidence is not None:
            properties['confidence'] = node.confidence
        if node.source_text:
            properties['source_text'] = node.source_text
        
        node_responses.append(NodeResponse(
            id=node.node_id,
            label=node.label,
            type=node.type,
            properties=properties
        ))
    
    edge_responses = []
    for edge in edges:
        properties = edge.properties or {}
        if edge.confidence is not None:
            properties['confidence'] = edge.confidence
        if edge.source_text:
            properties['source_text'] = edge.source_text
        
        edge_responses.append(EdgeResponse(
            source=edge.source_node_id,
            target=edge.target_node_id,
            relationship=edge.relationship,
            properties=properties
        ))
    
    metadata = GraphMetadata(
        extraction_date=graph_version.extraction_date,
        model_used=graph_version.model_used,
        total_nodes=len(nodes),
        total_edges=len(edges),
        version=graph_version.version
    )
    
    return KnowledgeGraphResponse(
        document_id=document_id,
        version=graph_version.version,
        nodes=node_responses,
        edges=edge_responses,
        metadata=metadata
    )

@router.get("/{document_id}/versions", response_model=List[GraphVersionResponse])
async def get_document_versions(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get all versions of a document's knowledge graph"""
    
    # Check if document exists
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get all versions
    versions = db.query(GraphVersion).filter(GraphVersion.document_id == document_id).order_by(desc(GraphVersion.version)).all()
    
    version_responses = []
    for version in versions:
        # Count nodes and edges
        node_count = db.query(Node).filter(Node.graph_version_id == version.id).count()
        edge_count = db.query(Edge).filter(Edge.graph_version_id == version.id).count()
        
        version_responses.append(GraphVersionResponse(
            version=version.version,
            extraction_date=version.extraction_date,
            model_used=version.model_used,
            status=version.status,
            total_nodes=node_count,
            total_edges=edge_count
        ))
    
    return version_responses

@router.get("/{document_id}/status", response_model=ExtractionStatus)
async def get_extraction_status(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get current extraction status for a document"""
    
    # Get document
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get latest version
    latest_version = db.query(GraphVersion).filter(
        GraphVersion.document_id == document_id
    ).order_by(desc(GraphVersion.version)).first()
    
    if not latest_version:
        return ExtractionStatus(
            document_id=document_id,
            status="not_started",
            message="No extraction has been started"
        )
    
    return ExtractionStatus(
        document_id=document_id,
        status=latest_version.status,
        message=latest_version.error_message,
        version=latest_version.version
    )

@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get list of all uploaded documents"""
    
    documents = db.query(Document).offset(skip).limit(limit).all()
    return documents

@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Delete a document and all its associated data"""
    
    # Get document
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete file
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # Delete from database (cascade will handle related records)
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}

# Background task function
async def extract_knowledge_graph_task(document_id: int, db: Session):
    """Background task to extract knowledge graph"""
    
    # Get fresh database session for background task
    from app.database.connection import SessionLocal
    db = SessionLocal()
    
    try:
        # Get document
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return
        
        # Create new graph version
        latest_version = db.query(GraphVersion).filter(
            GraphVersion.document_id == document_id
        ).order_by(desc(GraphVersion.version)).first()
        
        new_version = (latest_version.version + 1) if latest_version else 1
        
        graph_version = GraphVersion(
            document_id=document_id,
            version=new_version,
            model_used=settings.ai_model,
            status="processing"
        )
        db.add(graph_version)
        db.commit()
        db.refresh(graph_version)
        
        # Extract knowledge graph
        ai_service = AIService()
        result = await ai_service.extract_knowledge_graph(document.text_content)
        
        # Save nodes
        for node_data in result.get('nodes', []):
            node = Node(
                graph_version_id=graph_version.id,
                node_id=node_data.get('id'),
                label=node_data.get('label'),
                type=node_data.get('type'),
                confidence=node_data.get('properties', {}).get('confidence'),
                source_text=node_data.get('properties', {}).get('source_text'),
                properties=node_data.get('properties')
            )
            db.add(node)
        
        # Save edges
        for edge_data in result.get('edges', []):
            edge = Edge(
                graph_version_id=graph_version.id,
                source_node_id=edge_data.get('source'),
                target_node_id=edge_data.get('target'),
                relationship=edge_data.get('relationship'),
                confidence=edge_data.get('properties', {}).get('confidence'),
                source_text=edge_data.get('properties', {}).get('source_text'),
                properties=edge_data.get('properties')
            )
            db.add(edge)
        
        # Update status
        graph_version.status = "completed"
        db.commit()
        
    except Exception as e:
        # Update status to failed
        graph_version.status = "failed"
        graph_version.error_message = str(e)
        db.commit()
        
    finally:
        db.close()