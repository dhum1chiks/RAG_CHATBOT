"""
Data models and schemas for Smart Farming Assistant
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from enum import Enum
import uuid


class MessageType(Enum):
    """WebSocket message types"""
    USER_MESSAGE = "user_message"
    ASSISTANT_RESPONSE = "assistant_response"
    TOOL_EXECUTION = "tool_execution"
    DOCUMENT_CITATION = "document_citation"
    ERROR = "error"
    SYSTEM_STATUS = "system_status"


class ToolType(Enum):
    """Available tool types"""
    CRM = "crm"
    WEATHER = "weather"
    PRICE = "price"
    CALCULATOR = "calculator"


class SecuritySeverity(Enum):
    """Security event severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Document and RAG Models
@dataclass
class DocumentChunk:
    """Document chunk with embeddings and metadata"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    source_document: str = ""
    chunk_index: int = 0
    overlap_tokens: int = 0
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class Document:
    """Agricultural document with metadata"""
    id: str
    title: str
    content: str
    source_type: str  # "pdf", "text", "web"
    authority_score: float
    last_updated: datetime
    categories: List[str]
    file_path: Optional[str] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())


@dataclass
class RetrievalResult:
    """RAG retrieval results with metadata"""
    chunks: List[DocumentChunk]
    similarity_scores: List[float]
    total_tokens: int
    retrieval_time_ms: int
    query: str = ""


# User and Session Models
@dataclass
class UserProfile:
    """User profile for CRM functionality"""
    session_id: str
    name: Optional[str] = None
    location: Optional[str] = None
    crop_types: List[str] = field(default_factory=list)
    farm_size: Optional[float] = None
    experience_level: str = "beginner"  # "beginner", "intermediate", "expert"
    created_at: datetime = field(default_factory=datetime.now)
    last_active: datetime = field(default_factory=datetime.now)
    preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationEntry:
    """Single conversation entry"""
    timestamp: datetime
    query: str
    response: str
    tools_used: List[str] = field(default_factory=list)
    documents_cited: List[str] = field(default_factory=list)
    response_time_ms: int = 0
    session_id: str = ""


@dataclass
class UserContext:
    """Complete user context for conversation"""
    profile: UserProfile
    conversation_history: List[ConversationEntry] = field(default_factory=list)
    current_session: Optional[Dict[str, Any]] = None
    preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionState:
    """WebSocket session state"""
    session_id: str
    connected_at: datetime
    last_activity: datetime
    is_active: bool = True
    user_profile: Optional[UserProfile] = None


# Tool Data Models
@dataclass
class WeatherData:
    """Weather information from external APIs"""
    location: str
    temperature: float
    humidity: float
    precipitation: float
    wind_speed: float
    conditions: str
    timestamp: datetime
    forecast_date: Optional[date] = None
    uv_index: Optional[float] = None
    pressure: Optional[float] = None


@dataclass
class AgricultureWeather:
    """Agricultural-specific weather conditions"""
    location: str
    growing_degree_days: float
    soil_temperature: Optional[float]
    frost_risk: bool
    irrigation_recommendation: str
    planting_conditions: str
    harvest_conditions: str
    timestamp: datetime


@dataclass
class PriceData:
    """Commodity price information"""
    commodity: str
    price: float
    currency: str
    unit: str
    market: str
    timestamp: datetime
    change_24h: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[float] = None


@dataclass
class MarketSummary:
    """Market summary with multiple commodities"""
    date: date
    commodities: List[PriceData]
    market_trends: Dict[str, str]
    regional_variations: Dict[str, List[PriceData]]


@dataclass
class SoilTest:
    """Soil test results for fertilizer calculations"""
    ph: float
    nitrogen: float
    phosphorus: float
    potassium: float
    organic_matter: float
    cec: Optional[float] = None  # Cation Exchange Capacity
    test_date: Optional[date] = None
    location: Optional[str] = None


@dataclass
class FertilizerRecommendation:
    """Fertilizer application recommendation"""
    nitrogen: float
    phosphorus: float
    potassium: float
    application_rate: float
    timing: str
    notes: List[str] = field(default_factory=list)
    cost_estimate: Optional[float] = None


@dataclass
class YieldEstimate:
    """Crop yield estimation"""
    estimated_yield: float
    unit: str
    confidence_level: float
    factors_considered: List[str]
    recommendations: List[str]
    field_size: float
    crop_type: str


# Tool Execution Models
@dataclass
class ToolResult:
    """Result from tool execution"""
    tool_name: str
    success: bool
    data: Dict[str, Any]
    execution_time_ms: int
    error_message: Optional[str] = None
    cache_ttl: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ToolInfo:
    """Tool metadata and configuration"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    timeout_ms: int
    cache_enabled: bool
    required_apis: List[str] = field(default_factory=list)


# WebSocket Message Models
@dataclass
class WebSocketMessage:
    """WebSocket message structure"""
    type: MessageType
    session_id: str
    content: str
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = field(default_factory=datetime.now)


# Security Models
@dataclass
class SecurityEvent:
    """Security event for audit logging"""
    timestamp: datetime
    event_type: str
    session_id: str
    details: Dict[str, Any]
    severity: SecuritySeverity
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


# Error Models
@dataclass
class ErrorResponse:
    """Structured error response"""
    error_type: str
    message: str
    user_message: str
    retry_after: Optional[int] = None
    fallback_available: bool = False
    timestamp: datetime = field(default_factory=datetime.now)


# Performance Models
@dataclass
class PerformanceMetrics:
    """System performance metrics"""
    timestamp: datetime
    response_time_ms: int
    memory_usage_mb: float
    cpu_usage_percent: float
    active_sessions: int
    tool_execution_times: Dict[str, float]
    rag_retrieval_time_ms: int
    llm_generation_time_ms: int