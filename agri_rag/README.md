# AgriRAG - Agricultural Knowledge Assistant

A complete RAG (Retrieval-Augmented Generation) system for agricultural knowledge, powered by local LLM (Ollama) with graph-based knowledge retrieval.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React + Vite)                  │
│  - Modern chat interface                                     │
│  - Real-time status indicators                               │
│  - Knowledge graph visualization                             │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP/REST API
┌────────────────────▼────────────────────────────────────────┐
│                  Backend (FastAPI)                           │
│  - Chat endpoint with session management                     │
│  - CRM integration for user tracking                         │
│  - Health monitoring                                         │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼──────┐         ┌────────▼────────┐
│  GraphRAG    │         │  Ollama (LLM)   │
│  Service     │         │  - llama3.2     │
│              │         │  - mistral      │
│ - ChromaDB   │         │  - etc.         │
│ - NetworkX   │         └─────────────────┘
│ - Embeddings │
└──────────────┘
```

## 📋 Features

- **Local LLM Integration**: Uses Ollama for privacy-focused, offline AI responses
- **Graph-Enhanced RAG**: Retrieves related context using knowledge graph relationships
- **Vector Search**: ChromaDB for semantic similarity search
- **Session Management**: Tracks user conversations and history
- **CRM Integration**: Stores user interactions for personalized responses
- **Real-time Status**: Frontend displays system health (RAG + LLM status)
- **Modern UI**: Beautiful glassmorphic design with smooth animations

## 🚀 Quick Start

### Prerequisites

1. **Python 3.10+**
2. **Node.js 18+**
3. **Ollama** - [Install from ollama.ai](https://ollama.ai)

### Installation

#### 1. Install Ollama and Pull a Model

```bash
# Install Ollama (macOS/Linux)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model (choose one or more)
ollama pull llama3.2        # Recommended: Fast and capable
ollama pull mistral         # Alternative: Good for technical content
ollama pull llama2          # Alternative: Smaller, faster
```

#### 2. Setup Backend

```bash
cd scraper

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Build the RAG index (if not already done)
python3 index_rag.py

# Start the backend server
python3 rag_api.py
```

The backend will start on `http://localhost:8000`

#### 3. Setup Frontend

```bash
cd client

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will start on `http://localhost:5173`

## 📁 Project Structure

```
scraper/
├── rag_api.py                 # FastAPI backend with Ollama integration
├── graph_rag_service.py       # GraphRAG implementation
├── index_rag.py               # RAG indexing pipeline
├── requirements.txt           # Python dependencies
├── data/
│   ├── chroma_db/            # Vector database
│   └── processed/            # Processed text chunks
│       ├── agri_qa/          # Q&A documents
│       ├── extension/        # Extension articles
│       └── fao/              # FAO documents
├── client/                    # React frontend
│   ├── src/
│   │   ├── App.jsx           # Main application
│   │   ├── App.css           # Styles
│   │   └── main.jsx          # Entry point
│   └── package.json
└── README.md
```

## 🔧 Configuration

### Change LLM Model

Edit `rag_api.py` and modify the model name:

```python
response = ollama.chat(
    model='llama3.2',  # Change to: mistral, llama2, etc.
    messages=[...]
)
```

### Adjust RAG Parameters

In `graph_rag_service.py`:

```python
def query(self, text, top_k=5):  # Increase top_k for more context
    # ...
```

### Backend Port

In `rag_api.py`:

```python
uvicorn.run(app, host="0.0.0.0", port=8000)  # Change port here
```

## 🧪 Testing

### Test RAG System

```bash
# Query the index directly
python index_rag.py --query "How to manage wheat rust?"

# Test GraphRAG service
python graph_rag_service.py
```

### Test API Endpoints

```bash
# Health check
curl http://localhost:8000/api/health

# List available models
curl http://localhost:8000/api/models

# Test chat
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"text": "What are cover crops?", "session_id": "test_user"}'
```

## 📊 API Endpoints

### POST `/api/chat`
Main chat endpoint for user queries.

**Request:**
```json
{
  "text": "How to manage wheat rust?",
  "session_id": "user_123"
}
```

**Response:**
```json
{
  "role": "assistant",
  "content": "Based on agricultural research...",
  "sources": ["FAO_Wheat_Management", "Extension_Rust_Control"],
  "graph_nodes": ["wheat_rust", "fungicide", "crop_rotation"]
}
```

### GET `/api/health`
System health check.

**Response:**
```json
{
  "status": "healthy",
  "rag_initialized": true,
  "ollama_available": true
}
```

### GET `/api/models`
List available Ollama models.

### GET `/api/crm/{user_id}`
Get user CRM data.

## 🎨 Frontend Features

- **Status Indicators**: Real-time RAG and LLM status
- **Error Handling**: Clear error messages and retry logic
- **Sample Questions**: Quick-start buttons for common queries
- **Knowledge Graph**: Shows related topics from graph traversal
- **Source Citations**: Displays document sources for each answer
- **Responsive Design**: Works on desktop and mobile

## 🐛 Troubleshooting

### Backend won't start
- Check if port 8000 is available
- Ensure ChromaDB index exists: `python index_rag.py`
- Verify Python dependencies: `pip install -r requirements.txt`

### Ollama connection fails
- Check if Ollama is running: `ollama list`
- Start Ollama service: `ollama serve`
- Verify model is downloaded: `ollama pull llama3.2`

### Frontend can't connect
- Ensure backend is running on port 8000
- Check CORS settings in `rag_api.py`
- Verify frontend is using correct API URL

### Slow responses
- Use a smaller model: `ollama pull llama2`
- Reduce `top_k` in GraphRAG query
- Check system resources (RAM, CPU)

## 🔒 Security Notes

- All data stays local (no external API calls)
- Ollama runs on your machine
- ChromaDB is file-based and local
- No user data is sent to external services

## 📈 Performance Tips

1. **Use GPU acceleration**: Ollama automatically uses GPU if available
2. **Adjust context window**: Smaller contexts = faster responses
3. **Cache embeddings**: Sentence transformers cache models locally
4. **Optimize chunk size**: Balance between context and speed

## 🤝 Contributing

1. Add more agricultural documents to `data/processed/`
2. Run indexing: `python index_rag.py`
3. Test with new queries
4. Submit improvements!

## 📝 License

MIT License - Feel free to use and modify!

## 🙏 Acknowledgments

- **Ollama**: Local LLM runtime
- **ChromaDB**: Vector database
- **Sentence Transformers**: Embedding models
- **FastAPI**: Modern Python web framework
- **React + Vite**: Frontend framework
