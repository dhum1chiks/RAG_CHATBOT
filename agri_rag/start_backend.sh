#!/bin/bash

# AgriRAG Backend Startup Script
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting AgriRAG Backend..."

# Check if virtual environment exists
if [ ! -d "$SCRIPT_DIR/venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$SCRIPT_DIR/venv"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source "$SCRIPT_DIR/venv/bin/activate"

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r "$SCRIPT_DIR/requirements.txt"

# Check if environment is configured
if [ ! -f "$SCRIPT_DIR/.env" ]; then
    echo "Warning: .env not found. Copying from .env.example..."
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo "Please edit $SCRIPT_DIR/.env and set AGRI_RAG_API_KEY before starting."
    exit 1
fi

# Check if Ollama is running
echo "Checking Ollama..."
if ! curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo "Ollama is not running. Start it with: ollama serve"
    echo "Then pull a model: ollama pull qwen2.5:0.5b"
    exit 1
fi

# Build ChromaDB index if missing
if [ ! -d "$SCRIPT_DIR/data/chroma_db" ]; then
    echo "ChromaDB index not found. Building index..."
    cd "$SCRIPT_DIR/scraper" && python scrape_agriculture_rag.py
    cd "$SCRIPT_DIR/backend" && python index_rag.py
fi

# Start the backend
echo "Starting FastAPI server on http://localhost:8001"
cd "$SCRIPT_DIR/backend"
python rag_api.py
