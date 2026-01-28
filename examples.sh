#!/bin/bash

# Document Intelligence API - Example Calls
# Base URL: http://localhost:8000/api/v1

API_URL="http://localhost:8000/api/v1"
SAMPLE_PDF="sample_document.pdf"

echo "================================================"
echo "Document Intelligence API - Example Usage"
echo "================================================"
echo ""

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. Health Check
echo -e "${BLUE}1. Health Check${NC}"
echo "Command: curl -X GET \"$API_URL/health\""
echo ""
curl -X GET "$API_URL/health" -H "accept: application/json" | python -m json.tool
echo ""
echo ""

# 2. Upload a Document (assuming sample_document.pdf exists)
echo -e "${BLUE}2. Upload Document${NC}"
echo "Command: curl -X POST \"$API_URL/upload\" -F \"file=@$SAMPLE_PDF\""
echo ""

if [ -f "$SAMPLE_PDF" ]; then
    UPLOAD_RESPONSE=$(curl -s -X POST "$API_URL/upload" \
        -H "accept: application/json" \
        -F "file=@$SAMPLE_PDF")
    
    echo "$UPLOAD_RESPONSE" | python -m json.tool
    
    # Extract document_id from response
    DOC_ID=$(echo "$UPLOAD_RESPONSE" | grep -o '"document_id":"[^"]*' | cut -d'"' -f4)
    echo ""
    echo "Document ID: $DOC_ID"
    echo ""
    echo ""
else
    echo "Note: $SAMPLE_PDF not found. Please provide a sample PDF file."
    echo "Using mock document ID for remaining examples..."
    DOC_ID="550e8400-e29b-41d4-a716-446655440000"
    echo ""
    echo ""
fi

# 3. List All Documents
echo -e "${BLUE}3. List All Documents${NC}"
echo "Command: curl -X GET \"$API_URL/documents\""
echo ""
curl -s -X GET "$API_URL/documents" \
    -H "accept: application/json" | python -m json.tool
echo ""
echo ""

# 4. Get Document Info
echo -e "${BLUE}4. Get Document Info${NC}"
echo "Command: curl -X GET \"$API_URL/documents/{document_id}\""
echo "Using document_id: $DOC_ID"
echo ""
curl -s -X GET "$API_URL/documents/$DOC_ID" \
    -H "accept: application/json" | python -m json.tool
echo ""
echo ""

# 5. Get Document Chunks
echo -e "${BLUE}5. Get Document Chunks${NC}"
echo "Command: curl -X GET \"$API_URL/documents/{document_id}/chunks\""
echo ""
curl -s -X GET "$API_URL/documents/$DOC_ID/chunks" \
    -H "accept: application/json" | python -m json.tool
echo ""
echo ""

# 6. Ask a Question (Specific Document)
echo -e "${BLUE}6. Ask Question About Specific Document${NC}"
echo "Command: curl -X POST \"$API_URL/ask\" -H \"Content-Type: application/json\" -d {...}"
echo ""

QUESTION_RESPONSE=$(curl -s -X POST "$API_URL/ask" \
    -H "Content-Type: application/json" \
    -d "{
        \"document_id\": \"$DOC_ID\",
        \"question\": \"What are the main topics discussed in this document?\",
        \"top_k\": 5
    }")

echo "$QUESTION_RESPONSE" | python -m json.tool
echo ""
echo ""

# 7. Ask a Question (All Documents)
echo -e "${BLUE}7. Ask Question Across All Documents${NC}"
echo "Command: curl -X POST \"$API_URL/ask\" -H \"Content-Type: application/json\" -d {...}"
echo ""

curl -s -X POST "$API_URL/ask" \
    -H "Content-Type: application/json" \
    -d "{
        \"question\": \"Summarize the key information\",
        \"top_k\": 3
    }" | python -m json.tool
echo ""
echo ""

# 8. Complex Query with Different Questions
echo -e "${BLUE}8. Multiple Question Examples${NC}"
echo ""

QUESTIONS=(
    "What is the purpose of this document?"
    "Who are the stakeholders mentioned?"
    "What are the main conclusions?"
    "What time period does this cover?"
)

for i in "${!QUESTIONS[@]}"; do
    echo -e "${YELLOW}Question $((i+1)): ${QUESTIONS[$i]}${NC}"
    curl -s -X POST "$API_URL/ask" \
        -H "Content-Type: application/json" \
        -d "{
            \"question\": \"${QUESTIONS[$i]}\",
            \"top_k\": 3
        }" | python -m json.tool
    echo ""
done

echo -e "${GREEN}✓ Examples completed${NC}"
