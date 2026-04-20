# Design Document

## Overview

The Smart Farming Assistant is an AI-powered conversational system that extends an existing FastAPI + WebSocket + LLM platform with Retrieval-Augmented Generation (RAG) capabilities and specialized agricultural tools. The system provides farmers, agronomists, and agricultural students with grounded, contextual advice on crop diseases, soil management, weather-based recommendations, fertilizer usage, and market information.

### Key Design Principles

1. **Grounded Intelligence**: All responses are backed by authoritative agricultural documents through RAG
2. **Real-time Interaction**: Streaming responses via WebSocket with <2s response times
3. **Tool Integration**: Seamless coordination of CRM, Weather, Price, and Calculator tools
4. **Scalability**: Support for 10+ concurrent users with horizontal scaling capability
5. **Reliability**: 99% uptime with graceful error handling and data persistence

### System Capabilities

- **Document-Grounded Responses**: RAG system with 50-100 agricultural documents
- **Personalized Experience**: CRM tool maintaining user profiles and conversation history
- **Real-time Data**: Weather forecasts and commodity prices via external APIs
- **Agricultural Calculations**: Fertilizer ratios, yield estimates, and unit conversions
- **Multi-tool Orchestration**: Asynchronous execution with timeout handling
- **Production Ready**: Docker containerization with Vercel deployment support

## Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Interface]
        WS[WebSocket Connection]
    end
    
    subgraph "API Gateway"
        FASTAPI[FastAPI Server]
        AUTH[Authentication]
        RATE[Rate Limiting]
    end
    
    subgraph "Core Services"
        CM[Conversation Manager]
        TO[Tool Orchestrator]
        RAG[RAG System]
    end
    
    subgraph "RAG Components"
        EMB[Embedding Model<br/>all-MiniLM-L6-v2]
        VDB[Vector Database<br/>ChromaDB]
        LLM[Mistral-7B-Instruct<br/>GGUF]
        DC[Document Collection<br/>50-100 PDFs]
    end
    
    subgraph "Tools"
        CRM[CRM Tool<br/>SQLite/JSON]
        WEATHER[Weather Tool<br/>OpenWeatherMap]
        PRICE[Price Tool<br/>Commodity APIs]
        CALC[Calculator Tool<br/>Agricultural Math]
    end
    
    subgraph "External Services"
        OWM[OpenWeatherMap API]
        COMMODITY[Commodity Price APIs]
    end
    
    subgraph "Storage"
        SQLITE[SQLite Database]
        FILES[File Storage]
        CACHE[Redis Cache]
    end
    
    WEB --> WS
    WS --> FASTAPI
    FASTAPI --> AUTH
    FASTAPI --> RATE
    FASTAPI --> CM
    
    CM --> TO
    CM --> RAG
    
    RAG --> EMB
    RAG --> VDB
    RAG --> LLM
    VDB --> DC
    
    TO --> CRM
    TO --> WEATHER
    TO --> PRICE
    TO --> CALC
    
    WEATHER --> OWM
    PRICE --> COMMODITY
    
    CRM --> SQLITE
    VDB --> FILES
    WEATHER --> CACHE
    PRICE --> CACHE
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant WebSocket
    participant ConversationManager
    participant ToolOrchestrator
    participant RAGSystem
    participant Tools
    participant LLM
    
    User->>WebSocket: Send agricultural query
    WebSocket->>ConversationManager: Route message
    ConversationManager->>ToolOrchestrator: Analyze query for tool needs
    ConversationManager->>RAGSystem: Retrieve relevant documents
    
    par Tool Execution
        ToolOrchestrator->>Tools: Execute CRM/Weather/Price/Calculator
        Tools-->>ToolOrchestrator: Return results
    and Document Retrieval
        RAGSystem->>RAGSystem: Semantic search
        RAGSystem-->>ConversationManager: Return document chunks
    end
    
    ConversationManager->>LLM: Generate response with context
    LLM-->>WebSocket: Stream tokens
    WebSocket-->>User: Real-time response
```

## Components and Interfaces

### RAG System Architecture

```mermaid
graph LR
    subgraph "Document Processing Pipeline"
        PDF[PDF Documents] --> CHUNK[Document Chunker]
        CHUNK --> EMB_GEN[Embedding Generator]
        EMB_GEN --> VDB_STORE[Vector Store]
    end
    
    subgraph "Query Processing Pipeline"
        QUERY[User Query] --> EMB_QUERY[Query Embedding]
        EMB_QUERY --> SEARCH[Similarity Search]
        VDB_STORE --> SEARCH
        SEARCH --> CONTEXT[Context Assembly]
        CONTEXT --> LLM_INPUT[LLM Input]
    end
    
    subgraph "Response Generation"
        LLM_INPUT --> LLM_PROC[LLM Processing]
        LLM_PROC --> STREAM[Token Streaming]
        STREAM --> RESPONSE[Grounded Response]
    end
```

### Core Components

#### 1. RAG System (`rag_system.py`)

**Purpose**: Implements Retrieval-Augmented Generation for grounded agricultural responses

**Key Interfaces**:
```python
class RAGSystem:
    async def retrieve_documents(self, query: str, top_k: int = 3) -> List[DocumentChunk]
    async def generate_response(self, query: str, context: List[DocumentChunk], tools_results: Dict) -> AsyncIterator[str]
    async def ingest_documents(self, documents: List[Document]) -> None
```

**Responsibilities**:
- Document ingestion and chunking with overlap strategy
- Vector embedding generation using all-MiniLM-L6-v2
- Semantic similarity search in ChromaDB
- Context management for LLM input
- Response generation with document citations

#### 2. Tool Orchestrator (`tool_orchestrator.py`)

**Purpose**: Coordinates execution of multiple tools and integrates results

**Key Interfaces**:
```python
class ToolOrchestrator:
    async def execute_tools(self, query: str, user_context: UserContext) -> Dict[str, Any]
    async def determine_required_tools(self, query: str) -> List[ToolType]
    async def integrate_results(self, tool_results: Dict[str, Any]) -> str
```

**Responsibilities**:
- Query analysis for tool requirement determination
- Asynchronous tool execution with timeout handling
- Result integration and formatting
- Error handling and graceful degradation

#### 3. Conversation Manager (`conversation_manager.py`)

**Purpose**: Manages WebSocket connections and conversation state

**Key Interfaces**:
```python
class ConversationManager:
    async def handle_message(self, session_id: str, message: str) -> None
    async def stream_response(self, session_id: str, response_generator: AsyncIterator[str]) -> None
    def get_session_context(self, session_id: str) -> UserContext
```

**Responsibilities**:
- WebSocket connection management
- Session state maintenance
- Real-time token streaming
- Conversation history tracking

### Tool Components

#### 1. CRM Tool (`tools/crm_tool.py`)

**Purpose**: Customer relationship management for farmer profiles and history

**Key Interfaces**:
```python
class CRMTool:
    async def create_user_profile(self, session_id: str, user_info: UserInfo) -> UserProfile
    async def update_user_info(self, session_id: str, updates: Dict[str, Any]) -> None
    async def get_user_profile(self, session_id: str) -> Optional[UserProfile]
    async def add_conversation_entry(self, session_id: str, query: str, response: str) -> None
```

#### 2. Weather Tool (`tools/weather_tool.py`)

**Purpose**: Real-time weather data via OpenWeatherMap API

**Key Interfaces**:
```python
class WeatherTool:
    async def get_current_weather(self, location: str) -> WeatherData
    async def get_forecast(self, location: str, days: int = 5) -> List[WeatherData]
    async def get_agricultural_conditions(self, location: str) -> AgricultureWeather
```

#### 3. Price Tool (`tools/price_tool.py`)

**Purpose**: Commodity price information with caching

**Key Interfaces**:
```python
class PriceTool:
    async def get_commodity_price(self, commodity: str, region: str = None) -> PriceData
    async def get_price_trends(self, commodity: str, days: int = 30) -> List[PriceData]
    async def get_market_summary(self) -> MarketSummary
```

#### 4. Calculator Tool (`tools/calculator_tool.py`)

**Purpose**: Agricultural calculations and unit conversions

**Key Interfaces**:
```python
class CalculatorTool:
    def calculate_fertilizer_ratio(self, soil_test: SoilTest, crop_type: str) -> FertilizerRecommendation
    def estimate_yield(self, field_size: float, crop_type: str, conditions: Dict) -> YieldEstimate
    def convert_units(self, value: float, from_unit: str, to_unit: str) -> float
```

## Data Models

### Core Data Models

#### Document and RAG Models

```python
@dataclass
class DocumentChunk:
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]]
    source_document: str
    chunk_index: int
    overlap_tokens: int

@dataclass
class Document:
    id: str
    title: str
    content: str
    source_type: str  # "pdf", "text", "web"
    authority_score: float
    last_updated: datetime
    categories: List[str]

@dataclass
class RetrievalResult:
    chunks: List[DocumentChunk]
    similarity_scores: List[float]
    total_tokens: int
    retrieval_time_ms: int
```

#### User and Session Models

```python
@dataclass
class UserProfile:
    session_id: str
    name: Optional[str]
    location: Optional[str]
    crop_types: List[str]
    farm_size: Optional[float]
    experience_level: str  # "beginner", "intermediate", "expert"
    created_at: datetime
    last_active: datetime

@dataclass
class UserContext:
    profile: UserProfile
    conversation_history: List[ConversationEntry]
    current_session: SessionState
    preferences: Dict[str, Any]

@dataclass
class ConversationEntry:
    timestamp: datetime
    query: str
    response: str
    tools_used: List[str]
    documents_cited: List[str]
    response_time_ms: int
```

#### Tool Data Models

```python
@dataclass
class WeatherData:
    location: str
    temperature: float
    humidity: float
    precipitation: float
    wind_speed: float
    conditions: str
    timestamp: datetime
    forecast_date: Optional[date]

@dataclass
class PriceData:
    commodity: str
    price: float
    currency: str
    unit: str
    market: str
    timestamp: datetime
    change_24h: Optional[float]

@dataclass
class FertilizerRecommendation:
    nitrogen: float
    phosphorus: float
    potassium: float
    application_rate: float
    timing: str
    notes: List[str]

@dataclass
class YieldEstimate:
    estimated_yield: float
    unit: str
    confidence_level: float
    factors_considered: List[str]
    recommendations: List[str]
```

### Database Schemas

#### SQLite Schema for CRM Data

```sql
-- User profiles table
CREATE TABLE user_profiles (
    session_id TEXT PRIMARY KEY,
    name TEXT,
    location TEXT,
    crop_types TEXT, -- JSON array
    farm_size REAL,
    experience_level TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    preferences TEXT -- JSON object
);

-- Conversation history table
CREATE TABLE conversation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    tools_used TEXT, -- JSON array
    documents_cited TEXT, -- JSON array
    response_time_ms INTEGER,
    FOREIGN KEY (session_id) REFERENCES user_profiles(session_id)
);

-- Tool execution logs
CREATE TABLE tool_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    tool_name TEXT NOT NULL,
    execution_time_ms INTEGER,
    success BOOLEAN,
    error_message TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES user_profiles(session_id)
);

-- Cache table for external API results
CREATE TABLE api_cache (
    cache_key TEXT PRIMARY KEY,
    data TEXT NOT NULL, -- JSON data
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### ChromaDB Collection Schema

```python
# Vector database collections
COLLECTIONS = {
    "agricultural_documents": {
        "embedding_function": "all-MiniLM-L6-v2",
        "metadata_schema": {
            "source_document": str,
            "chunk_index": int,
            "document_type": str,  # "crop_disease", "soil_health", "fertilizer", etc.
            "authority_score": float,
            "last_updated": str,
            "categories": list,
            "language": str
        }
    }
}
```

## API Design

### WebSocket API Contract

The system maintains the existing WebSocket API contract while extending functionality:

```python
# Message Types
class MessageType(Enum):
    USER_MESSAGE = "user_message"
    ASSISTANT_RESPONSE = "assistant_response"
    TOOL_EXECUTION = "tool_execution"
    DOCUMENT_CITATION = "document_citation"
    ERROR = "error"
    SYSTEM_STATUS = "system_status"

# WebSocket Message Format
@dataclass
class WebSocketMessage:
    type: MessageType
    session_id: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = field(default_factory=datetime.now)
```

### Tool Integration API

```python
# Tool execution interface
class ToolInterface:
    async def execute(self, query: str, context: UserContext) -> ToolResult
    def get_tool_info(self) -> ToolInfo
    def validate_input(self, input_data: Dict[str, Any]) -> bool

@dataclass
class ToolResult:
    tool_name: str
    success: bool
    data: Dict[str, Any]
    execution_time_ms: int
    error_message: Optional[str] = None
    cache_ttl: Optional[int] = None

@dataclass
class ToolInfo:
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    timeout_ms: int
    cache_enabled: bool
```

### REST API Endpoints

```python
# Health and monitoring endpoints
@app.get("/health")
async def health_check() -> Dict[str, str]

@app.get("/metrics")
async def get_metrics() -> Dict[str, Any]

# Document management endpoints
@app.post("/documents/ingest")
async def ingest_documents(documents: List[Document]) -> Dict[str, str]

@app.get("/documents/search")
async def search_documents(query: str, top_k: int = 5) -> List[DocumentChunk]

# User management endpoints
@app.get("/users/{session_id}/profile")
async def get_user_profile(session_id: str) -> UserProfile

@app.put("/users/{session_id}/profile")
async def update_user_profile(session_id: str, updates: Dict[str, Any]) -> UserProfile
```

## RAG Pipeline Architecture

### Document Processing Pipeline

```mermaid
graph TD
    A[PDF Documents] --> B[PDF Parser]
    B --> C[Text Extraction]
    C --> D[Document Chunker]
    D --> E[Chunk Overlap Handler]
    E --> F[Metadata Extractor]
    F --> G[Embedding Generator]
    G --> H[Vector Database Storage]
    
    subgraph "Chunking Strategy"
        D1[Fixed Size: 512 tokens]
        D2[Overlap: 50 tokens]
        D3[Sentence Boundary Respect]
    end
    
    D --> D1
    D --> D2
    D --> D3
```

### Query Processing Pipeline

```mermaid
graph TD
    A[User Query] --> B[Query Preprocessing]
    B --> C[Query Embedding]
    C --> D[Similarity Search]
    D --> E[Result Ranking]
    E --> F[Context Assembly]
    F --> G[LLM Input Preparation]
    
    subgraph "Search Strategy"
        D1[Semantic Similarity]
        D2[Keyword Matching]
        D3[Category Filtering]
    end
    
    D --> D1
    D --> D2
    D --> D3
```

### Implementation Details

#### Document Chunking Strategy

```python
class DocumentChunker:
    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    
    def chunk_document(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk document with overlap, respecting sentence boundaries
        """
        sentences = self._split_into_sentences(document.content)
        chunks = []
        current_chunk = []
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = len(self.tokenizer.encode(sentence))
            
            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                # Create chunk with overlap
                chunk_content = " ".join(current_chunk)
                chunks.append(self._create_chunk(document, chunk_content, len(chunks)))
                
                # Start new chunk with overlap
                overlap_sentences = self._get_overlap_sentences(current_chunk)
                current_chunk = overlap_sentences + [sentence]
                current_tokens = sum(len(self.tokenizer.encode(s)) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_tokens += sentence_tokens
        
        # Add final chunk
        if current_chunk:
            chunk_content = " ".join(current_chunk)
            chunks.append(self._create_chunk(document, chunk_content, len(chunks)))
        
        return chunks
```

#### Embedding and Retrieval

```python
class EmbeddingManager:
    def __init__(self):
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.vector_db = chromadb.Client()
        self.collection = self.vector_db.create_collection("agricultural_documents")
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for text chunks"""
        return self.model.encode(texts, convert_to_tensor=False).tolist()
    
    async def similarity_search(self, query: str, top_k: int = 3) -> List[DocumentChunk]:
        """Perform semantic similarity search"""
        query_embedding = await self.generate_embeddings([query])
        
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        return self._format_search_results(results)
```

## Performance Optimization Strategies

### Response Time Optimization

1. **Parallel Processing**
   - Concurrent tool execution using asyncio
   - Parallel document retrieval and embedding generation
   - Asynchronous API calls with connection pooling

2. **Caching Strategy**
   - Redis cache for weather and price data (TTL: 15 minutes)
   - In-memory cache for frequently accessed documents
   - User profile caching with write-through strategy

3. **Model Optimization**
   - GGUF quantized model for faster inference
   - Batch processing for embeddings
   - Context window management to prevent truncation

### Scalability Patterns

```python
# Connection pooling for external APIs
class APIConnectionPool:
    def __init__(self, max_connections: int = 10):
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=max_connections),
            timeout=aiohttp.ClientTimeout(total=5.0)
        )
    
    async def make_request(self, url: str, **kwargs) -> Dict[str, Any]:
        async with self.session.get(url, **kwargs) as response:
            return await response.json()

# Async tool execution with timeout
class AsyncToolExecutor:
    async def execute_tools_parallel(self, tools: List[Tool], context: UserContext) -> Dict[str, ToolResult]:
        tasks = []
        for tool in tools:
            task = asyncio.create_task(
                asyncio.wait_for(tool.execute(context), timeout=5.0)
            )
            tasks.append((tool.name, task))
        
        results = {}
        for tool_name, task in tasks:
            try:
                results[tool_name] = await task
            except asyncio.TimeoutError:
                results[tool_name] = ToolResult(
                    tool_name=tool_name,
                    success=False,
                    error_message="Tool execution timeout",
                    execution_time_ms=5000
                )
        
        return results
```

### Memory Management

```python
class MemoryManager:
    def __init__(self, max_memory_mb: int = 2048):
        self.max_memory_mb = max_memory_mb
        self.conversation_cache = {}
        self.document_cache = {}
    
    def check_memory_usage(self) -> float:
        """Monitor memory usage and trigger cleanup if needed"""
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        
        if memory_mb > self.max_memory_mb * 0.8:
            self._cleanup_caches()
        
        return memory_mb / self.max_memory_mb
    
    def _cleanup_caches(self):
        """Implement LRU cache cleanup"""
        # Remove oldest conversation entries
        # Clear document cache for unused documents
        # Force garbage collection
        gc.collect()
```
## Error Handling

### Error Classification and Response Strategy

```python
class ErrorType(Enum):
    TOOL_TIMEOUT = "tool_timeout"
    API_UNAVAILABLE = "api_unavailable"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    INVALID_INPUT = "invalid_input"
    DOCUMENT_NOT_FOUND = "document_not_found"
    MODEL_ERROR = "model_error"
    DATABASE_ERROR = "database_error"
    NETWORK_ERROR = "network_error"

@dataclass
class ErrorResponse:
    error_type: ErrorType
    message: str
    user_message: str
    retry_after: Optional[int] = None
    fallback_available: bool = False
```

### Graceful Degradation Patterns

1. **Tool Failure Handling**
   ```python
   async def handle_tool_failure(self, tool_name: str, error: Exception, context: UserContext) -> str:
       if tool_name == "weather":
           return "Weather data temporarily unavailable. Using general seasonal guidance."
       elif tool_name == "price":
           return "Price data unavailable. Providing general market trends."
       elif tool_name == "crm":
           # Continue without personalization
           return "Continuing with general agricultural advice."
   ```

2. **API Resilience**
   ```python
   class ResilientAPIClient:
       async def call_with_retry(self, api_call: Callable, max_retries: int = 3) -> Any:
           for attempt in range(max_retries):
               try:
                   return await api_call()
               except aiohttp.ClientError as e:
                   if attempt == max_retries - 1:
                       raise
                   await asyncio.sleep(2 ** attempt)  # Exponential backoff
   ```

3. **RAG System Fallbacks**
   ```python
   async def get_response_with_fallback(self, query: str) -> str:
       try:
           # Primary: RAG with document retrieval
           documents = await self.retrieve_documents(query)
           return await self.generate_grounded_response(query, documents)
       except Exception as e:
           # Fallback: Direct LLM response with warning
           return await self.generate_direct_response(query, include_warning=True)
   ```

### Circuit Breaker Pattern

```python
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    async def call(self, func: Callable) -> Any:
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise CircuitBreakerOpenError()
        
        try:
            result = await func()
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
            
            raise e
```

## Testing Strategy

### Testing Approach Overview

The Smart Farming Assistant requires comprehensive testing across multiple dimensions:

1. **Unit Tests**: Individual component functionality and business logic
2. **Integration Tests**: Component interaction and external API integration  
3. **Performance Tests**: Response time, throughput, and scalability validation
4. **End-to-End Tests**: Complete user workflow validation
5. **Load Tests**: Concurrent user simulation and system stress testing

### Unit Testing Strategy

**Core Components Testing**:
- RAG System: Document chunking, embedding generation, similarity search
- Tool Orchestrator: Tool selection, parallel execution, result integration
- Individual Tools: CRM operations, weather API calls, price data retrieval, calculations
- Conversation Manager: Session management, WebSocket handling, message routing

**Test Categories**:
- **Functional Tests**: Verify correct behavior with valid inputs
- **Edge Case Tests**: Handle boundary conditions and invalid inputs
- **Error Handling Tests**: Validate graceful failure and recovery
- **Performance Tests**: Ensure response time requirements are met

**Example Unit Tests**:

```python
class TestRAGSystem:
    async def test_document_chunking_with_overlap(self):
        """Test document chunking maintains overlap and respects boundaries"""
        document = Document(content="Long agricultural text...", title="Test Doc")
        chunks = await self.rag_system.chunk_document(document)
        
        assert len(chunks) > 1
        assert all(chunk.overlap_tokens == 50 for chunk in chunks[1:])
        assert all(len(chunk.content.split()) <= 512 for chunk in chunks)
    
    async def test_similarity_search_returns_relevant_docs(self):
        """Test semantic search returns agriculturally relevant documents"""
        query = "tomato blight disease treatment"
        results = await self.rag_system.retrieve_documents(query, top_k=3)
        
        assert len(results) == 3
        assert all(result.similarity_score > 0.5 for result in results)
        assert any("tomato" in result.content.lower() for result in results)

class TestToolOrchestrator:
    async def test_parallel_tool_execution(self):
        """Test tools execute in parallel within timeout"""
        query = "weather forecast for corn planting in Iowa"
        start_time = time.time()
        
        results = await self.orchestrator.execute_tools(query, self.user_context)
        execution_time = time.time() - start_time
        
        assert execution_time < 2.0  # Combined execution under 2 seconds
        assert "weather" in results
        assert "crm" in results
        assert all(result.success for result in results.values())

class TestWeatherTool:
    async def test_weather_api_integration(self):
        """Test weather API returns valid data structure"""
        weather_data = await self.weather_tool.get_current_weather("Iowa City, IA")
        
        assert weather_data.temperature is not None
        assert weather_data.humidity is not None
        assert weather_data.location == "Iowa City, IA"
        assert weather_data.timestamp is not None
    
    async def test_weather_caching_behavior(self):
        """Test weather data is cached appropriately"""
        # First call should hit API
        data1 = await self.weather_tool.get_current_weather("Iowa City, IA")
        
        # Second call should use cache
        start_time = time.time()
        data2 = await self.weather_tool.get_current_weather("Iowa City, IA")
        cache_time = time.time() - start_time
        
        assert cache_time < 0.1  # Cache response should be very fast
        assert data1.temperature == data2.temperature
```

### Integration Testing Strategy

**API Integration Tests**:
- External API connectivity and response validation
- Error handling for API failures and rate limits
- Cache behavior and TTL validation

**Database Integration Tests**:
- SQLite operations for CRM data persistence
- ChromaDB vector operations and search accuracy
- Data consistency across system restarts

**WebSocket Integration Tests**:
- Real-time message streaming
- Session management and reconnection handling
- Concurrent user session isolation

### Performance Testing Requirements

**Response Time Benchmarks**:
- RAG retrieval + tool execution: < 2 seconds combined
- Vector similarity search: < 500ms
- LLM token generation: ≥ 10 tokens/second
- Individual tool execution: < 2 seconds each

**Scalability Testing**:
- Concurrent user sessions: 10+ simultaneous users
- Memory usage: < 80% of available system memory
- Database query performance under load
- WebSocket connection stability

**Load Testing Scenarios**:

```python
class LoadTestScenarios:
    async def test_concurrent_users(self):
        """Simulate 10 concurrent users with realistic query patterns"""
        users = []
        for i in range(10):
            user_task = asyncio.create_task(
                self.simulate_user_session(f"user_{i}", duration=300)
            )
            users.append(user_task)
        
        results = await asyncio.gather(*users, return_exceptions=True)
        
        # Validate all users completed successfully
        assert all(not isinstance(result, Exception) for result in results)
        
        # Check system performance metrics
        assert self.system_monitor.avg_response_time < 2.0
        assert self.system_monitor.memory_usage < 0.8
    
    async def simulate_user_session(self, user_id: str, duration: int):
        """Simulate realistic user interaction patterns"""
        queries = [
            "What's the weather forecast for corn planting?",
            "How do I treat tomato blight?",
            "What are current soybean prices?",
            "Calculate fertilizer needs for 100 acres",
            "Best irrigation schedule for wheat"
        ]
        
        session_start = time.time()
        while time.time() - session_start < duration:
            query = random.choice(queries)
            response = await self.send_query(user_id, query)
            assert response is not None
            
            # Wait between queries (realistic user behavior)
            await asyncio.sleep(random.uniform(10, 30))
```

### End-to-End Testing

**Complete User Workflows**:
1. New user onboarding and profile creation
2. Multi-turn conversation with tool integration
3. Document-grounded response generation with citations
4. Error recovery and graceful degradation
5. Session persistence across reconnections

**Test Automation Framework**:

```python
class E2ETestFramework:
    async def test_complete_farming_consultation(self):
        """Test complete user journey from onboarding to advice"""
        # 1. User connects and creates profile
        session_id = await self.connect_user()
        await self.create_user_profile(session_id, {
            "name": "John Farmer",
            "location": "Iowa",
            "crop_types": ["corn", "soybeans"],
            "farm_size": 500
        })
        
        # 2. User asks weather-dependent question
        response1 = await self.send_message(session_id, 
            "Should I plant corn this week based on weather?")
        
        assert "weather" in response1.tools_used
        assert "forecast" in response1.content.lower()
        assert len(response1.document_citations) > 0
        
        # 3. User asks for disease identification
        response2 = await self.send_message(session_id,
            "My corn leaves have brown spots. What could this be?")
        
        assert len(response2.document_citations) > 0
        assert "disease" in response2.content.lower()
        
        # 4. User requests price information
        response3 = await self.send_message(session_id,
            "What are current corn prices in my area?")
        
        assert "price" in response3.tools_used
        assert "crm" in response3.tools_used  # Should use location from profile
        
        # 5. Validate conversation history is maintained
        profile = await self.get_user_profile(session_id)
        assert len(profile.conversation_history) == 3
```

This comprehensive testing strategy ensures the Smart Farming Assistant meets all performance requirements while maintaining reliability and accuracy across diverse agricultural use cases.
## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Document Chunking Preserves Content and Maintains Overlap

*For any* agricultural document, when split into chunks, each chunk should maintain proper overlap with adjacent chunks, respect token limits, and preserve the original content when concatenated.

**Validates: Requirements 1.6**

### Property 2: Embedding Generation Produces Valid Vectors

*For any* valid text chunk, the embedding model should generate a vector representation with consistent dimensions and valid numerical properties (no NaN/infinity values).

**Validates: Requirements 1.7**

### Property 3: Vector Storage Round-Trip Preserves Data

*For any* document chunk with embeddings and metadata, storing in the vector database and retrieving should return equivalent data with preserved embeddings and metadata.

**Validates: Requirements 1.8**

### Property 4: Document Retrieval Returns Relevant Results

*For any* user query, the RAG system should retrieve at least the requested number of document chunks (when sufficient documents exist) with similarity scores in descending order.

**Validates: Requirements 2.1, 2.2**

### Property 5: Response Generation Incorporates Retrieved Context

*For any* query with retrieved document chunks, the generated response should reference or incorporate content from the retrieved documents and include proper citations.

**Validates: Requirements 2.3, 2.4**

### Property 6: Context Management Handles Large Inputs

*For any* query that would exceed the LLM context window, the system should gracefully truncate or summarize the context while maintaining the most relevant information.

**Validates: Requirements 2.5**

### Property 7: CRM Data Persistence and Retrieval

*For any* valid user profile data, storing the profile should allow exact retrieval by session ID, and updates should be reflected in subsequent retrievals.

**Validates: Requirements 3.1, 3.2, 3.4, 3.5**

### Property 8: Conversation History Accumulation

*For any* sequence of user queries and responses, the conversation history should accumulate all entries in chronological order and be retrievable by session ID.

**Validates: Requirements 3.3**

### Property 9: Weather Tool Location Fallback

*For any* user with a stored location in their profile, weather requests without explicit location should use the stored location as fallback.

**Validates: Requirements 4.4**

### Property 10: Price Tool Query Parameter Handling

*For any* valid crop type and geographic region combination, the price tool should construct appropriate API queries and handle the parameters correctly.

**Validates: Requirements 5.3**

### Property 11: Price Data Caching Behavior

*For any* price query, repeated identical requests within the cache TTL should return cached data without additional API calls.

**Validates: Requirements 5.5**

### Property 12: Fertilizer Calculation Mathematical Consistency

*For any* valid soil test results, fertilizer ratio calculations should produce mathematically consistent results that satisfy nutrient balance equations and remain stable for identical inputs.

**Validates: Requirements 6.1**

### Property 13: Yield Estimation Proportionality

*For any* field parameters, yield estimates should maintain proportional relationships (larger fields produce proportionally larger yields, better conditions increase yields).

**Validates: Requirements 6.2**

### Property 14: Unit Conversion Round-Trip Accuracy

*For any* valid agricultural unit conversion, converting from unit A to unit B and back to unit A should return the original value within acceptable precision limits.

**Validates: Requirements 6.3**

### Property 15: Calculator Input Validation

*For any* invalid input parameters (negative values, impossible ratios, invalid units), the calculator should reject the input and provide appropriate error messages.

**Validates: Requirements 6.4**

### Property 16: Tool Orchestration Coordination

*For any* query requiring multiple tools, the orchestrator should execute all required tools and integrate their results into a coherent response.

**Validates: Requirements 7.1, 7.5**

### Property 17: Tool Execution Error Handling

*For any* tool execution failure, the orchestrator should handle the error gracefully, continue with available tools, and provide appropriate user feedback.

**Validates: Requirements 7.4**

### Property 18: Tool Execution Logging

*For any* tool execution (successful or failed), the system should create appropriate log entries with execution details and timing information.

**Validates: Requirements 7.6**

### Property 19: Conversation Context Preservation

*For any* multi-turn conversation, the conversation manager should maintain context across exchanges, allowing references to previous queries and responses.

**Validates: Requirements 8.6**

### Property 20: Data Persistence Across Restarts

*For any* user data stored in the system, the data should survive system restarts and be retrievable in its original form.

**Validates: Requirements 10.1**

### Property 21: Atomic Data Operations

*For any* data modification operation, the system should ensure atomicity - either the entire operation succeeds or no changes are made.

**Validates: Requirements 10.6**

### Property 22: API Retry with Exponential Backoff

*For any* failed API request, the system should implement exponential backoff timing that increases delay between retries according to the backoff algorithm.

**Validates: Requirements 11.2**

### Property 23: API Response Validation

*For any* external API response, the system should validate the response structure and data types before processing, rejecting invalid responses.

**Validates: Requirements 11.3**

### Property 24: Data Encryption at Rest

*For any* sensitive user data stored in the system, the data should be encrypted using industry-standard encryption and not be readable in plain text.

**Validates: Requirements 12.1**

### Property 25: Input Sanitization

*For any* user input received by the system, malicious content (SQL injection, XSS, etc.) should be sanitized or rejected before processing.

**Validates: Requirements 12.2**

### Property 26: Security Event Logging

*For any* security-relevant event (authentication, authorization, input validation failures), the system should create appropriate audit log entries.

**Validates: Requirements 12.5**
## Security Considerations

### Authentication and Authorization

```python
class SecurityManager:
    def __init__(self):
        self.session_store = SecureSessionStore()
        self.rate_limiter = RateLimiter()
        self.input_validator = InputValidator()
    
    async def authenticate_session(self, session_id: str) -> bool:
        """Validate session authenticity and freshness"""
        session = await self.session_store.get_session(session_id)
        return session and not session.is_expired()
    
    async def authorize_action(self, session_id: str, action: str) -> bool:
        """Check if session is authorized for specific action"""
        session = await self.session_store.get_session(session_id)
        return session and action in session.permissions
```

### Data Protection Strategy

1. **Encryption at Rest**
   - AES-256 encryption for all stored user data
   - Separate encryption keys for different data types
   - Key rotation policy with automated key management

2. **Encryption in Transit**
   - TLS 1.3 for all external API communications
   - WSS (WebSocket Secure) for client connections
   - Certificate pinning for critical API endpoints

3. **Data Minimization**
   - Store only necessary user information
   - Automatic data purging for inactive sessions
   - Anonymization of conversation logs for analytics

### Input Validation and Sanitization

```python
class InputValidator:
    def __init__(self):
        self.sql_injection_patterns = [
            r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)\b)",
            r"(--|#|/\*|\*/)",
            r"(\b(UNION|OR|AND)\b.*\b(SELECT|INSERT|UPDATE|DELETE)\b)"
        ]
        self.xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\w+\s*="
        ]
    
    def sanitize_input(self, user_input: str) -> str:
        """Sanitize user input to prevent injection attacks"""
        # Remove potential SQL injection patterns
        for pattern in self.sql_injection_patterns:
            user_input = re.sub(pattern, "", user_input, flags=re.IGNORECASE)
        
        # Remove potential XSS patterns
        for pattern in self.xss_patterns:
            user_input = re.sub(pattern, "", user_input, flags=re.IGNORECASE)
        
        # HTML escape remaining content
        return html.escape(user_input)
    
    def validate_session_id(self, session_id: str) -> bool:
        """Validate session ID format and prevent injection"""
        return bool(re.match(r"^[a-zA-Z0-9\-_]{32,128}$", session_id))
```

### Rate Limiting and Abuse Prevention

```python
class RateLimiter:
    def __init__(self):
        self.redis_client = redis.Redis()
        self.limits = {
            "queries_per_minute": 30,
            "queries_per_hour": 500,
            "tool_calls_per_minute": 10
        }
    
    async def check_rate_limit(self, session_id: str, action: str) -> bool:
        """Check if action is within rate limits"""
        key = f"rate_limit:{session_id}:{action}"
        current_count = await self.redis_client.get(key) or 0
        
        if int(current_count) >= self.limits.get(f"{action}_per_minute", 100):
            return False
        
        # Increment counter with expiration
        await self.redis_client.incr(key)
        await self.redis_client.expire(key, 60)
        return True
```

### Security Monitoring and Alerting

```python
class SecurityMonitor:
    def __init__(self):
        self.alert_manager = AlertManager()
        self.security_logger = SecurityLogger()
    
    async def log_security_event(self, event_type: str, session_id: str, details: Dict[str, Any]):
        """Log security events for audit and monitoring"""
        event = SecurityEvent(
            timestamp=datetime.utcnow(),
            event_type=event_type,
            session_id=session_id,
            details=details,
            severity=self._determine_severity(event_type)
        )
        
        await self.security_logger.log_event(event)
        
        if event.severity >= SecuritySeverity.HIGH:
            await self.alert_manager.send_alert(event)
    
    def _determine_severity(self, event_type: str) -> SecuritySeverity:
        high_severity_events = [
            "injection_attempt",
            "rate_limit_exceeded",
            "unauthorized_access"
        ]
        return SecuritySeverity.HIGH if event_type in high_severity_events else SecuritySeverity.LOW
```

## Deployment Architecture

### Docker Containerization

```dockerfile
# Multi-stage build for optimized production image
FROM python:3.11-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim as production

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create app user
RUN useradd --create-home --shell /bin/bash app
USER app
WORKDIR /home/app

# Copy application code
COPY --chown=app:app . .

# Create necessary directories
RUN mkdir -p data/documents data/vector_db data/crm logs

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start application
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Configuration

```python
# config/settings.py
from pydantic import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Application settings
    app_name: str = "Smart Farming Assistant"
    debug: bool = False
    log_level: str = "INFO"
    
    # Database settings
    database_url: str = "sqlite:///./data/crm/farming_assistant.db"
    vector_db_path: str = "./data/vector_db"
    
    # Model settings
    llm_model_path: str = "./models/mistral-7b-instruct.gguf"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # API settings
    openweather_api_key: Optional[str] = None
    commodity_api_key: Optional[str] = None
    
    # Performance settings
    max_concurrent_sessions: int = 10
    llm_context_window: int = 4096
    vector_search_top_k: int = 3
    
    # Security settings
    session_timeout_minutes: int = 60
    rate_limit_per_minute: int = 30
    encryption_key: Optional[str] = None
    
    # Cache settings
    redis_url: Optional[str] = None
    cache_ttl_minutes: int = 15
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
```

### Cloud Deployment (Vercel)

```json
{
  "version": 2,
  "name": "smart-farming-assistant",
  "builds": [
    {
      "src": "main.py",
      "use": "@vercel/python",
      "config": {
        "maxLambdaSize": "50mb"
      }
    }
  ],
  "routes": [
    {
      "src": "/ws",
      "dest": "/main.py"
    },
    {
      "src": "/(.*)",
      "dest": "/main.py"
    }
  ],
  "env": {
    "OPENWEATHER_API_KEY": "@openweather-api-key",
    "COMMODITY_API_KEY": "@commodity-api-key",
    "ENCRYPTION_KEY": "@encryption-key"
  },
  "functions": {
    "main.py": {
      "maxDuration": 30
    }
  }
}
```

### Kubernetes Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: smart-farming-assistant
  labels:
    app: smart-farming-assistant
spec:
  replicas: 3
  selector:
    matchLabels:
      app: smart-farming-assistant
  template:
    metadata:
      labels:
        app: smart-farming-assistant
    spec:
      containers:
      - name: smart-farming-assistant
        image: smart-farming-assistant:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          value: "postgresql://user:pass@postgres:5432/farming_db"
        - name: REDIS_URL
          value: "redis://redis:6379"
        - name: OPENWEATHER_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: openweather-key
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        volumeMounts:
        - name: model-storage
          mountPath: /home/app/models
        - name: document-storage
          mountPath: /home/app/data/documents
      volumes:
      - name: model-storage
        persistentVolumeClaim:
          claimName: model-pvc
      - name: document-storage
        persistentVolumeClaim:
          claimName: document-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: smart-farming-assistant-service
spec:
  selector:
    app: smart-farming-assistant
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Monitoring and Observability

```python
# monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics definitions
REQUEST_COUNT = Counter('farming_assistant_requests_total', 'Total requests', ['method', 'endpoint'])
REQUEST_DURATION = Histogram('farming_assistant_request_duration_seconds', 'Request duration')
ACTIVE_SESSIONS = Gauge('farming_assistant_active_sessions', 'Number of active sessions')
TOOL_EXECUTION_TIME = Histogram('farming_assistant_tool_execution_seconds', 'Tool execution time', ['tool_name'])
RAG_RETRIEVAL_TIME = Histogram('farming_assistant_rag_retrieval_seconds', 'RAG retrieval time')
LLM_GENERATION_TIME = Histogram('farming_assistant_llm_generation_seconds', 'LLM generation time')

class MetricsCollector:
    def __init__(self):
        self.start_time = time.time()
    
    def record_request(self, method: str, endpoint: str, duration: float):
        REQUEST_COUNT.labels(method=method, endpoint=endpoint).inc()
        REQUEST_DURATION.observe(duration)
    
    def record_tool_execution(self, tool_name: str, duration: float):
        TOOL_EXECUTION_TIME.labels(tool_name=tool_name).observe(duration)
    
    def update_active_sessions(self, count: int):
        ACTIVE_SESSIONS.set(count)
    
    def record_rag_retrieval(self, duration: float):
        RAG_RETRIEVAL_TIME.observe(duration)
    
    def record_llm_generation(self, duration: float):
        LLM_GENERATION_TIME.observe(duration)
```

This comprehensive design document provides a complete blueprint for implementing the Smart Farming Assistant with all required components, performance optimizations, security measures, and deployment strategies. The system is designed to meet all 14 requirements while maintaining scalability, reliability, and security standards suitable for production deployment.