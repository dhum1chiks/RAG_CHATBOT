# Smart Farming Assistant

An AI-powered agricultural chatbot system that extends FastAPI + WebSocket + LLM platform with Retrieval-Augmented Generation (RAG) capabilities and specialized agricultural tools.

## Features

- **Document-Grounded Responses**: RAG system with 50-100 agricultural documents
- **Real-time Interaction**: Streaming responses via WebSocket with <2s response times  
- **Agricultural Tools**: CRM, Weather, Price, and Calculator tools
- **Personalized Experience**: User profiles and conversation history
- **Production Ready**: Docker containerization with monitoring and logging

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Client    │────│  FastAPI + WS   │────│ Conversation    │
│                 │    │                 │    │ Manager         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
                       ┌─────────────────┐    ┌─────────────────┐
                       │  Tool           │────│  RAG System     │
                       │  Orchestrator   │    │                 │
                       └─────────────────┘    └─────────────────┘
                                │                        │
                    ┌───────────┼───────────┐           │
                    │           │           │           │
            ┌───────▼───┐ ┌─────▼─────┐ ┌──▼──┐ ┌─────▼─────┐
            │ CRM Tool  │ │Weather    │ │Price│ │ ChromaDB  │
            │           │ │Tool       │ │Tool │ │+ Mistral  │
            └───────────┘ └───────────┘ └─────┘ └───────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker (optional)
- Redis (optional, for caching)

### Installation

1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd smart-farming-assistant
   python scripts/setup.py
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Add agricultural documents**:
   ```bash
   # Place PDF documents in data/documents/
   mkdir -p data/documents
   # Add your agricultural PDFs here
   ```

4. **Run the application**:
   ```bash
   python main.py
   ```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# Or build manually
docker build -t smart-farming-assistant .
docker run -p 8000:8000 smart-farming-assistant
```

## Configuration

Key environment variables in `.env`:

```bash
# API Keys
OPENWEATHER_API_KEY=your_key_here
COMMODITY_API_KEY=your_key_here

# Model Settings  
LLM_MODEL_PATH=./models/mistral-7b-instruct.gguf
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Performance
MAX_CONCURRENT_SESSIONS=10
VECTOR_SEARCH_TOP_K=3
TOOL_TIMEOUT_SECONDS=5

# Storage
DATABASE_URL=sqlite:///./data/crm/farming_assistant.db
VECTOR_DB_PATH=./data/vector_db
DOCUMENTS_PATH=./data/documents
```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `GET /metrics` - System metrics (if enabled)
- `WS /ws` - WebSocket connection for chat

## Project Structure

```
smart-farming-assistant/
├── src/
│   ├── config/          # Configuration management
│   ├── core/            # Core utilities (logging, monitoring)
│   ├── rag/             # RAG system components
│   ├── tools/           # Agricultural tools (CRM, Weather, Price, Calculator)
│   ├── conversation/    # WebSocket and conversation management
│   └── models/          # Data models and schemas
├── tests/               # Test suite
├── data/                # Data storage
│   ├── documents/       # Agricultural documents
│   ├── vector_db/       # ChromaDB storage
│   └── crm/            # User data
├── models/              # LLM models
├── logs/                # Application logs
├── monitoring/          # Monitoring configuration
└── scripts/             # Setup and utility scripts
```

## Development

### Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test categories
pytest tests/unit/
pytest tests/integration/
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code  
flake8 src/ tests/

# Type checking
mypy src/
```

### Adding New Tools

1. Create tool class in `src/tools/`
2. Implement `ToolInterface` 
3. Register in `ToolOrchestrator`
4. Add tests in `tests/tools/`

## Monitoring

### Metrics

Access metrics at `http://localhost:8001/metrics` (Prometheus format)

Key metrics:
- Request duration and count
- Tool execution times
- RAG retrieval performance
- System resource usage

### Logging

Structured logging with configurable levels:
- Application logs: `logs/farming_assistant.log`
- Security events: Separate security logger
- Performance metrics: Dedicated performance logger

### Health Checks

- Application: `GET /health`
- Docker: Built-in health check
- Kubernetes: Liveness and readiness probes

## Security

- Input sanitization and validation
- Rate limiting (30 requests/minute default)
- Data encryption at rest
- Secure API communication (HTTPS)
- Audit logging for security events

## Performance

Target performance metrics:
- Response time: <2 seconds combined (RAG + tools)
- Vector search: <500ms
- LLM generation: ≥10 tokens/second
- Concurrent users: 10+ simultaneous sessions

## Troubleshooting

### Common Issues

1. **Model not found**:
   ```bash
   # Download model manually
   python scripts/setup.py
   ```

2. **ChromaDB errors**:
   ```bash
   # Clear vector database
   rm -rf data/vector_db
   # Restart application to reinitialize
   ```

3. **API rate limits**:
   - Check API key validity
   - Verify rate limits in external services
   - Enable caching with Redis

4. **Memory issues**:
   - Reduce `MAX_CONCURRENT_SESSIONS`
   - Use smaller model variant
   - Enable garbage collection monitoring

### Logs

Check logs for detailed error information:
```bash
tail -f logs/farming_assistant.log
```

## Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

## License

[License information]

## Support

For issues and questions:
- Check troubleshooting guide above
- Review logs for error details
- Open GitHub issue with reproduction steps