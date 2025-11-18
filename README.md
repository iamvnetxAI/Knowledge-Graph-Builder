# AI-Powered Knowledge Graph Builder

A backend service that extracts semantic entities and relationships from documents using AI/LLM to build knowledge graphs.

## Features

### Core Features
- **Document Upload**: Support for PDF, DOCX, TXT, and CSV files
- **Knowledge Graph Extraction**: AI-powered extraction of nodes (entities) and edges (relationships)
- **Structured JSON Output**: Returns knowledge graph in a standardized format
- **Versioning**: Maintains history of graph versions for each document

### Optional Features
- **Authentication**: JWT-based authentication
- **Multi-document Graph Merging**: Combine graphs from multiple documents
- **Source Text Highlighting**: Track which text contributed to each node/edge
- **Multiple Output Formats**: CSV and JSON-LD support

## Technology Stack

- **Backend**: FastAPI
- **Database**: SQLite (easily upgradeable to PostgreSQL)
- **File Storage**: Local uploads/ folder
- **AI Integration**: Ollama with llama3.1:8b (local AI processing)
- **Document Processing**: PyPDF2, python-docx, pandas

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- Ollama (for AI processing)

### Installation

1. Clone the repository
```bash
git clone <repository-url>
cd knowledge-graph-builder
```

2. Install dependencies
```bash
pip install -r requirements.txt
```

3. Install and setup Ollama
```bash
# Download Ollama from https://ollama.ai/
# Then run:
ollama serve
ollama pull llama3.1:8b
```

4. Set up environment variables
```bash
cp .env.example .env
# Default configuration works with local Ollama
```

5. Initialize database
```bash
python -m app.database.init_db
```

6. Start the server
```bash
python run_server.py
# or
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Interactive API docs: `http://localhost:8000/docs`
- ReDoc documentation: `http://localhost:8000/redoc`

### Core Endpoints

#### Upload Document
```http
POST /documents/upload
Content-Type: multipart/form-data

file: <document-file>
```

#### Extract Knowledge Graph
```http
POST /documents/{document_id}/extract
```

#### Get Knowledge Graph
```http
GET /documents/{document_id}/graph?version=<version_number>
```

#### List Document Versions
```http
GET /documents/{document_id}/versions
```

## Sample Usage

### 1. Upload a Document
```bash
curl -X POST "http://localhost:8000/documents/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample.pdf"
```

### 2. Extract Knowledge Graph
```bash
curl -X POST "http://localhost:8000/documents/123/extract" \
  -H "accept: application/json"
```

### 3. Retrieve Graph
```bash
curl -X GET "http://localhost:8000/documents/123/graph" \
  -H "accept: application/json"
```

## Database Schema

### Tables
- **documents**: Document metadata and content
- **graph_versions**: Version tracking for each document's graph
- **nodes**: Extracted entities
- **edges**: Relationships between entities

## Configuration

### Environment Variables
- `OLLAMA_HOST`: Ollama server URL (default: http://localhost:11434)
- `AI_MODEL`: Ollama model to use (default: llama3.1:8b)
- `AI_TEMPERATURE`: Model temperature (default: 0.1)
- `DATABASE_URL`: Database connection string (default: sqlite:///./knowledge_graph.db)
- `UPLOAD_DIR`: Directory for uploaded files (default: ./uploads)
- `MAX_FILE_SIZE`: Maximum file size in bytes (default: 10MB)

### AI Model Configuration

**Recommended Ollama Models:**
- `llama3.1:8b` ⭐ **Recommended** - Best balance of speed and accuracy (~4.7GB)
- `mistral:7b` - Good for relationship extraction (~4.1GB)  
- `llama3.1:70b` - Highest accuracy but requires 40GB+ RAM
- `phi3:14b` - Lightweight alternative (~7.9GB)

**Setup Ollama:**
```bash
# Install Ollama from https://ollama.ai/
ollama serve                    # Start server
ollama pull llama3.1:8b        # Download model
python ollama_setup.py         # Verify setup
```

## Development

### Project Structure
```
knowledge-graph-builder/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── models/              # Database models
│   ├── api/                 # API routes
│   ├── services/            # Business logic
│   ├── database/            # Database utilities
│   └── utils/               # Helper functions
├── uploads/                 # Uploaded files directory
├── tests/                   # Test files
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
└── README.md
```

### Running Tests
```bash
pytest tests/
```

## Sample Requests and Responses

### Upload Document Response
```json
{
  "document_id": "123",
  "filename": "sample.pdf",
  "file_type": "pdf",
  "upload_date": "2024-01-15T10:30:00Z",
  "status": "uploaded"
}
```

### Knowledge Graph Response
```json
{
  "document_id": "123",
  "version": 1,
  "nodes": [
    {
      "id": "n1",
      "label": "John Smith",
      "type": "Person",
      "properties": {
        "confidence": 0.95,
        "source_text": "John Smith is the CEO"
      }
    },
    {
      "id": "n2",
      "label": "Acme Corp",
      "type": "Organization",
      "properties": {
        "confidence": 0.90,
        "source_text": "CEO of Acme Corp"
      }
    }
  ],
  "edges": [
    {
      "source": "n1",
      "target": "n2",
      "relationship": "works_at",
      "properties": {
        "confidence": 0.88,
        "source_text": "John Smith is the CEO of Acme Corp"
      }
    }
  ],
  "metadata": {
    "extraction_date": "2024-01-15T10:35:00Z",
    "model_used": "gpt-3.5-turbo",
    "total_nodes": 2,
    "total_edges": 1
  }
}
```

## Assumptions and Design Decisions

1. **File Storage**: Files are stored locally in the uploads/ directory. For production, consider cloud storage.
2. **AI Model**: Uses Ollama with llama3.1:8b for local entity extraction. No external API keys required.
3. **Entity Types**: Supports Person, Organization, Location, Event, Concept, and custom types.
4. **Relationship Types**: Extracted dynamically by the AI model based on context.
5. **Versioning**: Each document extraction creates a new version, allowing rollback and comparison.
6. **Performance**: For large documents, extraction is performed asynchronously.

## License

MIT License