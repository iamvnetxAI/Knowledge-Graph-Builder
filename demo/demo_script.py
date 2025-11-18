#!/usr/bin/env python3
"""
Demo script for Knowledge Graph Builder API
This script demonstrates the core functionality of the API
"""

import requests
import json
import time
import os

# Configuration
BASE_URL = "http://localhost:8000"
SAMPLE_TEXT_FILE = "demo/sample_document.txt"

def create_sample_document():
    """Create a sample document for demonstration"""
    sample_content = """
    John Smith is the CEO of Acme Corporation, a technology company based in San Francisco.
    The company was founded in 2010 by John Smith and Sarah Johnson.
    Sarah Johnson currently serves as the Chief Technology Officer at Acme Corporation.
    
    Acme Corporation specializes in artificial intelligence and machine learning solutions.
    The company has offices in San Francisco, New York, and London.
    
    In 2020, Acme Corporation acquired TechStart Inc., a startup focused on data analytics.
    The acquisition was led by John Smith and approved by the board of directors.
    
    Dr. Michael Brown, a renowned AI researcher, joined Acme Corporation as Head of Research in 2021.
    He previously worked at Stanford University and MIT.
    
    The company's flagship product, AI Assistant Pro, was launched in 2019.
    It has over 1 million active users worldwide and is used by companies like Google, Microsoft, and Apple.
    """
    
    os.makedirs("demo", exist_ok=True)
    with open(SAMPLE_TEXT_FILE, "w") as f:
        f.write(sample_content.strip())
    
    print(f"Created sample document: {SAMPLE_TEXT_FILE}")

def test_api_connection():
    """Test if the API is running"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ API is running and healthy")
            return True
        else:
            print("❌ API is not responding correctly")
            return False
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to API. Make sure the server is running.")
        print("   Run: python run_server.py")
        return False

def test_ollama_connection():
    """Test if Ollama is running and model is available"""
    try:
        response = requests.get("http://localhost:11434/api/tags")
        if response.status_code == 200:
            models = response.json().get('models', [])
            model_names = [model.get('name', '') for model in models]
            if 'llama3.1:8b' in model_names:
                print("✅ Ollama is running with llama3.1:8b model")
                return True
            else:
                print("⚠️  Ollama is running but llama3.1:8b model not found")
                print("   Run: ollama pull llama3.1:8b")
                return False
        else:
            print("❌ Ollama server not responding")
            return False
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to Ollama. Make sure it's running:")
        print("   1. Install Ollama from https://ollama.ai/")
        print("   2. Run: ollama serve")
        print("   3. Run: ollama pull llama3.1:8b")
        return False

def upload_document():
    """Upload a document to the API"""
    print("\n📤 Uploading document...")
    
    with open(SAMPLE_TEXT_FILE, "rb") as file:
        files = {"file": ("sample_document.txt", file, "text/plain")}
        response = requests.post(f"{BASE_URL}/documents/upload", files=files)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Document uploaded successfully")
        print(f"   Document ID: {data['document_id']}")
        print(f"   Filename: {data['filename']}")
        print(f"   File type: {data['file_type']}")
        print(f"   Upload date: {data['upload_date']}")
        return data['document_id']
    else:
        print(f"❌ Failed to upload document: {response.text}")
        return None

def extract_knowledge_graph(document_id):
    """Extract knowledge graph from the document"""
    print(f"\n🧠 Extracting knowledge graph for document {document_id}...")
    
    response = requests.post(f"{BASE_URL}/documents/{document_id}/extract")
    
    if response.status_code == 200:
        print("✅ Knowledge graph extraction started")
        return True
    else:
        print(f"❌ Failed to start extraction: {response.text}")
        return False

def wait_for_extraction(document_id):
    """Wait for extraction to complete"""
    print("\n⏳ Waiting for extraction to complete...")
    
    max_attempts = 30  # 30 seconds max wait
    attempt = 0
    
    while attempt < max_attempts:
        response = requests.get(f"{BASE_URL}/documents/{document_id}/status")
        
        if response.status_code == 200:
            status_data = response.json()
            status = status_data.get('status')
            
            if status == 'completed':
                print("✅ Extraction completed successfully!")
                return True
            elif status == 'failed':
                print(f"❌ Extraction failed: {status_data.get('message', 'Unknown error')}")
                return False
            elif status in ['processing', 'uploaded']:
                print(f"   Status: {status}...")
                time.sleep(1)
                attempt += 1
            else:
                print(f"   Unknown status: {status}")
                time.sleep(1)
                attempt += 1
        else:
            print(f"   Failed to get status: {response.text}")
            time.sleep(1)
            attempt += 1
    
    print("❌ Extraction timed out")
    return False

def get_knowledge_graph(document_id):
    """Retrieve the knowledge graph"""
    print(f"\n📊 Retrieving knowledge graph for document {document_id}...")
    
    response = requests.get(f"{BASE_URL}/documents/{document_id}/graph")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Knowledge graph retrieved successfully!")
        print(f"\n📈 Graph Statistics:")
        print(f"   Document ID: {data['document_id']}")
        print(f"   Version: {data['version']}")
        print(f"   Total Nodes: {data['metadata']['total_nodes']}")
        print(f"   Total Edges: {data['metadata']['total_edges']}")
        print(f"   Extraction Date: {data['metadata']['extraction_date']}")
        print(f"   Model Used: {data['metadata']['model_used']}")
        
        # Show model info
        if data['metadata']['model_used'] == 'llama3.1:8b':
            print("   🦙 Using Ollama llama3.1:8b for local AI processing")
        
        print(f"\n🏷️  Entities (Nodes):")
        for node in data['nodes']:
            confidence = node['properties'].get('confidence', 'N/A')
            print(f"   • {node['label']} ({node['type']}) - Confidence: {confidence}")
        
        print(f"\n🔗 Relationships (Edges):")
        for edge in data['edges']:
            confidence = edge['properties'].get('confidence', 'N/A')
            print(f"   • {edge['source']} --[{edge['relationship']}]--> {edge['target']} - Confidence: {confidence}")
        
        return data
    else:
        print(f"❌ Failed to retrieve knowledge graph: {response.text}")
        return None

def get_document_versions(document_id):
    """Get all versions of the document's knowledge graph"""
    print(f"\n📚 Retrieving all versions for document {document_id}...")
    
    response = requests.get(f"{BASE_URL}/documents/{document_id}/versions")
    
    if response.status_code == 200:
        versions = response.json()
        print(f"✅ Found {len(versions)} version(s):")
        
        for version in versions:
            print(f"   Version {version['version']}:")
            print(f"     Status: {version['status']}")
            print(f"     Date: {version['extraction_date']}")
            print(f"     Model: {version['model_used']}")
            print(f"     Nodes: {version['total_nodes']}, Edges: {version['total_edges']}")
        
        return versions
    else:
        print(f"❌ Failed to retrieve versions: {response.text}")
        return None

def export_graph_to_json(graph_data, filename):
    """Export graph data to JSON file"""
    if graph_data:
        with open(filename, 'w') as f:
            json.dump(graph_data, f, indent=2, default=str)
        print(f"✅ Graph exported to {filename}")

def main():
    """Main demo function"""
    print("🚀 Knowledge Graph Builder API Demo (Ollama)")
    print("=" * 50)
    
    # Test Ollama connection
    if not test_ollama_connection():
        return
    
    # Test API connection
    if not test_api_connection():
        return
    
    # Create sample document
    create_sample_document()
    
    # Upload document
    document_id = upload_document()
    if not document_id:
        return
    
    # Extract knowledge graph
    if not extract_knowledge_graph(document_id):
        return
    
    # Wait for extraction to complete
    if not wait_for_extraction(document_id):
        return
    
    # Get knowledge graph
    graph_data = get_knowledge_graph(document_id)
    if graph_data:
        # Export to JSON
        export_filename = f"demo/knowledge_graph_{document_id}.json"
        export_graph_to_json(graph_data, export_filename)
    
    # Get document versions
    get_document_versions(document_id)
    
    print(f"\n✨ Demo completed successfully!")
    print(f"📁 Files created:")
    print(f"   • {SAMPLE_TEXT_FILE}")
    if graph_data:
        print(f"   • demo/knowledge_graph_{document_id}.json")

if __name__ == "__main__":
    main()