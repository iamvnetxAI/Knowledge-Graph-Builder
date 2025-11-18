import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import tempfile
import os

from app.main import app
from app.database.connection import get_db
from app.models.database import Base

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_root():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "Knowledge Graph Builder" in response.json()["message"]

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_upload_document(setup_database):
    """Test document upload"""
    # Create a temporary text file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as temp_file:
        temp_file.write("John Smith is the CEO of Acme Corporation.")
        temp_file_path = temp_file.name
    
    try:
        with open(temp_file_path, "rb") as file:
            response = client.post(
                "/documents/upload",
                files={"file": ("test.txt", file, "text/plain")}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "document_id" in data
        assert data["filename"] == "test.txt"
        assert data["file_type"] == "txt"
        
    finally:
        os.unlink(temp_file_path)

def test_list_documents(setup_database):
    """Test listing documents"""
    response = client.get("/documents/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_invalid_file_upload():
    """Test uploading invalid file type"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".xyz", delete=False) as temp_file:
        temp_file.write("test content")
        temp_file_path = temp_file.name
    
    try:
        with open(temp_file_path, "rb") as file:
            response = client.post(
                "/documents/upload",
                files={"file": ("test.xyz", file, "application/octet-stream")}
            )
        
        assert response.status_code == 400
        
    finally:
        os.unlink(temp_file_path)