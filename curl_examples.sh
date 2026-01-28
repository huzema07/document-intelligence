#!/bin/bash

# Quick Curl Examples for Document Intelligence API
# Make sure the server is running: python main.py

BASE_URL="http://localhost:8000/api/v1"

echo "========================================"
echo "Document Intelligence API - Curl Examples"
echo "========================================"
echo ""

# 1. Health Check
echo "1. Health Check"
echo "Command: curl $BASE_URL/health"
curl "$BASE_URL/health" | python -m json.tool
echo ""
echo ""

# 2. Upload a document
echo "2. Upload Document (create a test.pdf first)"
echo "Command: curl -X POST -F 'file=@test.pdf' $BASE_URL/upload"
echo ""
echo "If you have a test file: curl -X POST -F 'file=@your_file.pdf' $BASE_URL/upload"
echo ""
echo ""

# 3. List documents
echo "3. List Documents"
echo "Command: curl $BASE_URL/documents"
curl "$BASE_URL/documents" | python -m json.tool
echo ""
echo ""

# 4. Ask a question (generic)
echo "4. Ask Question"
echo "Command: curl -X POST -H 'Content-Type: application/json' -d '{...}' $BASE_URL/ask"
echo ""
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main topic?", "top_k": 3}' \
  "$BASE_URL/ask" | python -m json.tool
echo ""
echo ""

# 5. API Documentation
echo "5. API Documentation"
echo "Swagger UI: http://localhost:8000/api/docs"
echo "ReDoc: http://localhost:8000/api/redoc"
echo "OpenAPI JSON: http://localhost:8000/api/openapi.json"
