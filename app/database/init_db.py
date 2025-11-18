#!/usr/bin/env python3
"""
Database initialization script
Run with: python -m app.database.init_db
"""
from app.database.connection import create_tables, SessionLocal
from app.models.database import Document, GraphVersion, Node, Edge
from datetime import datetime
import json

def create_sample_data():
    """Create sample data for demonstration"""
    db = SessionLocal()
    
    try:
        # Check if sample data already exists
        if db.query(Document).first():
            print("Sample data already exists")
            return
        
        # Create sample document
        sample_doc = Document(
            filename="sample_company_info.txt",
            file_type="txt",
            upload_date=datetime.utcnow(),
            file_path="uploads/sample_company_info.txt",
            text_content="John Smith is the CEO of Acme Corporation. The company is located in New York and was founded in 2010. Sarah Johnson works as a Senior Developer at Acme Corporation and reports to John Smith.",
            file_size=200
        )
        db.add(sample_doc)
        db.commit()
        db.refresh(sample_doc)
        
        # Create sample graph version
        graph_version = GraphVersion(
            document_id=sample_doc.id,
            version=1,
            extraction_date=datetime.utcnow(),
            model_used="gpt-3.5-turbo",
            status="completed"
        )
        db.add(graph_version)
        db.commit()
        db.refresh(graph_version)
        
        # Create sample nodes
        nodes = [
            Node(
                graph_version_id=graph_version.id,
                node_id="n1",
                label="John Smith",
                type="Person",
                confidence=0.95,
                source_text="John Smith is the CEO of Acme Corporation",
                properties={"role": "CEO"}
            ),
            Node(
                graph_version_id=graph_version.id,
                node_id="n2",
                label="Acme Corporation",
                type="Organization",
                confidence=0.90,
                source_text="Acme Corporation",
                properties={"founded": "2010", "location": "New York"}
            ),
            Node(
                graph_version_id=graph_version.id,
                node_id="n3",
                label="New York",
                type="Location",
                confidence=0.85,
                source_text="located in New York",
                properties={"type": "city"}
            ),
            Node(
                graph_version_id=graph_version.id,
                node_id="n4",
                label="Sarah Johnson",
                type="Person",
                confidence=0.92,
                source_text="Sarah Johnson works as a Senior Developer",
                properties={"role": "Senior Developer"}
            )
        ]
        
        for node in nodes:
            db.add(node)
        
        # Create sample edges
        edges = [
            Edge(
                graph_version_id=graph_version.id,
                source_node_id="n1",
                target_node_id="n2",
                relationship="CEO_of",
                confidence=0.95,
                source_text="John Smith is the CEO of Acme Corporation"
            ),
            Edge(
                graph_version_id=graph_version.id,
                source_node_id="n2",
                target_node_id="n3",
                relationship="located_in",
                confidence=0.85,
                source_text="The company is located in New York"
            ),
            Edge(
                graph_version_id=graph_version.id,
                source_node_id="n4",
                target_node_id="n2",
                relationship="works_at",
                confidence=0.90,
                source_text="Sarah Johnson works as a Senior Developer at Acme Corporation"
            ),
            Edge(
                graph_version_id=graph_version.id,
                source_node_id="n4",
                target_node_id="n1",
                relationship="reports_to",
                confidence=0.85,
                source_text="reports to John Smith"
            )
        ]
        
        for edge in edges:
            db.add(edge)
        
        db.commit()
        print("Sample data created successfully")
        
    except Exception as e:
        print(f"Error creating sample data: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    print("Initializing database...")
    create_tables()
    print("Database tables created successfully")
    
    create_sample_data()
    print("Database initialization completed")

if __name__ == "__main__":
    main()