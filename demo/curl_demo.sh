#!/bin/bash
# cURL Demo for Knowledge Graph Builder API
# This script demonstrates the API using cURL commands

BASE_URL="http://localhost:8000"
SAMPLE_FILE="demo/sample_document.txt"

echo "🚀 Knowledge Graph Builder API - cURL Demo"
echo "============================================="

# Test API health
echo "1. Testing API health..."
curl -X GET "$BASE_URL/health" \
  -H "accept: application/json"
echo -e "\n"

# Create sample document if it doesn't exist
if [ ! -f "$SAMPLE_FILE" ]; then
    echo "Creating sample document..."
    mkdir -p demo
    cat > "$SAMPLE_FILE" << 'EOF'
John Smith is the CEO of Acme Corporation, a technology company based in San Francisco.
The company was founded in 2010 by John Smith and Sarah Johnson.
Sarah Johnson currently serves as the Chief Technology Officer at Acme Corporation.

Acme Corporation specializes in artificial intelligence and machine learning solutions.
The company has offices in San Francisco, New York, and London.

In 2020, Acme Corporation acquired TechStart Inc., a startup focused on data analytics.
The acquisition was led by John Smith and approved by the board of directors.

Dr. Michael Brown, a renowned AI researcher, joined Acme Corporation as Head of Research in 2021.
He previously worked at Stanford University and MIT.
EOF
fi

echo "2. Uploading document..."
UPLOAD_RESPONSE=$(curl -s -X POST "$BASE_URL/documents/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@$SAMPLE_FILE")

echo "$UPLOAD_RESPONSE" | jq '.'

# Extract document ID from response
DOCUMENT_ID=$(echo "$UPLOAD_RESPONSE" | jq -r '.document_id')

if [ "$DOCUMENT_ID" != "null" ] && [ -n "$DOCUMENT_ID" ]; then
    echo -e "\nDocument uploaded with ID: $DOCUMENT_ID"
    
    echo -e "\n3. Starting knowledge graph extraction..."
    curl -X POST "$BASE_URL/documents/$DOCUMENT_ID/extract" \
      -H "accept: application/json"
    echo -e "\n"
    
    echo -e "\n4. Checking extraction status..."
    for i in {1..10}; do
        STATUS_RESPONSE=$(curl -s -X GET "$BASE_URL/documents/$DOCUMENT_ID/status" \
          -H "accept: application/json")
        
        STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
        echo "Attempt $i - Status: $STATUS"
        
        if [ "$STATUS" = "completed" ]; then
            break
        elif [ "$STATUS" = "failed" ]; then
            echo "Extraction failed"
            exit 1
        fi
        
        sleep 2
    done
    
    echo -e "\n5. Retrieving knowledge graph..."
    curl -X GET "$BASE_URL/documents/$DOCUMENT_ID/graph" \
      -H "accept: application/json" | jq '.'
    
    echo -e "\n6. Listing document versions..."
    curl -X GET "$BASE_URL/documents/$DOCUMENT_ID/versions" \
      -H "accept: application/json" | jq '.'
    
    echo -e "\n7. Listing all documents..."
    curl -X GET "$BASE_URL/documents/" \
      -H "accept: application/json" | jq '.'
    
else
    echo "Failed to upload document"
    exit 1
fi

echo -e "\n✨ Demo completed!"