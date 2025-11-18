from sqlalchemy import Column, Integer, String, DateTime, Text, Float, ForeignKey, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship as db_relationship
from datetime import datetime

Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    file_path = Column(String, nullable=False)
    text_content = Column(Text, nullable=True)
    file_size = Column(Integer, nullable=False)
    
    # Relationships
    graph_versions = db_relationship("GraphVersion", back_populates="document", cascade="all, delete-orphan")

class GraphVersion(Base):
    __tablename__ = "graph_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    version = Column(Integer, nullable=False)
    extraction_date = Column(DateTime, default=datetime.utcnow)
    model_used = Column(String, nullable=False)
    status = Column(String, default="processing")  # processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Relationships
    document = db_relationship("Document", back_populates="graph_versions")
    nodes = db_relationship("Node", back_populates="graph_version", cascade="all, delete-orphan")
    edges = db_relationship("Edge", back_populates="graph_version", cascade="all, delete-orphan")

class Node(Base):
    __tablename__ = "nodes"
    
    id = Column(Integer, primary_key=True, index=True)
    graph_version_id = Column(Integer, ForeignKey("graph_versions.id"), nullable=False)
    node_id = Column(String, nullable=False)  # Unique within the graph version
    label = Column(String, nullable=False)
    type = Column(String, nullable=False)
    confidence = Column(Float, nullable=True)
    source_text = Column(Text, nullable=True)
    properties = Column(JSON, nullable=True)
    
    # Relationships
    graph_version = db_relationship("GraphVersion", back_populates="nodes")
    
class Edge(Base):
    __tablename__ = "edges"
    
    id = Column(Integer, primary_key=True, index=True)
    graph_version_id = Column(Integer, ForeignKey("graph_versions.id"), nullable=False)
    source_node_id = Column(String, nullable=False)
    target_node_id = Column(String, nullable=False)
    relationship = Column(String, nullable=False)
    confidence = Column(Float, nullable=True)
    source_text = Column(Text, nullable=True)
    properties = Column(JSON, nullable=True)
    
    # Relationships
    graph_version = db_relationship("GraphVersion", back_populates="edges")

# Optional: User authentication table
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)