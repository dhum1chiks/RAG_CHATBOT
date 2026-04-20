"""
Monitoring and metrics collection for Smart Farming Assistant
"""
import time
import psutil
from typing import Dict, Any, Optional
from prometheus_client import Counter, Histogram, Gauge, start_http_server
from dataclasses import dataclass
from datetime import datetime

from src.config.settings import settings
from src.core.logging import get_logger, LoggerMixin


# Prometheus metrics
REQUEST_COUNT = Counter(
    'farming_assistant_requests_total',
    'Total requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'farming_assistant_request_duration_seconds',
    'Request duration in seconds'
)

ACTIVE_SESSIONS = Gauge(
    'farming_assistant_active_sessions',
    'Number of active WebSocket sessions'
)

TOOL_EXECUTION_TIME = Histogram(
    'farming_assistant_tool_execution_seconds',
    'Tool execution time in seconds',
    ['tool_name', 'status']
)

RAG_RETRIEVAL_TIME = Histogram(
    'farming_assistant_rag_retrieval_seconds',
    'RAG document retrieval time in seconds'
)

LLM_GENERATION_TIME = Histogram(
    'farming_assistant_llm_generation_seconds',
    'LLM response generation time in seconds'
)

VECTOR_SEARCH_TIME = Histogram(
    'farming_assistant_vector_search_seconds',
    'Vector similarity search time in seconds'
)

MEMORY_USAGE = Gauge(
    'farming_assistant_memory_usage_bytes',
    'Memory usage in bytes'
)

CPU_USAGE = Gauge(
    'farming_assistant_cpu_usage_percent',
    'CPU usage percentage'
)

DATABASE_OPERATIONS = Counter(
    'farming_assistant_database_operations_total',
    'Database operations count',
    ['operation', 'table', 'status']
)


@dataclass
class PerformanceMetric:
    """Performance metric data structure"""
    name: str
    value: float
    unit: str
    timestamp: datetime
    context: Dict[str, Any]


class MetricsCollector(LoggerMixin):
    """Centralized metrics collection and monitoring"""
    
    def __init__(self):
        self.start_time = time.time()
        self.metrics_history: Dict[str, list] = {}
        
    def start_metrics_server(self, port: int = 8001) -> None:
        """Start Prometheus metrics server"""
        if settings.metrics_enabled:
            try:
                start_http_server(port)
                self.logger.info("Metrics server started", port=port)
            except Exception as e:
                self.logger.error("Failed to start metrics server", error=str(e))
    
    def record_request(
        self,
        method: str,
        endpoint: str,
        status: str,
        duration: float
    ) -> None:
        """Record HTTP request metrics"""
        REQUEST_COUNT.labels(
            method=method,
            endpoint=endpoint,
            status=status
        ).inc()
        REQUEST_DURATION.observe(duration)
        
        self.logger.debug(
            "Request recorded",
            method=method,
            endpoint=endpoint,
            status=status,
            duration=duration
        )
    
    def record_tool_execution(
        self,
        tool_name: str,
        duration: float,
        status: str = "success"
    ) -> None:
        """Record tool execution metrics"""
        TOOL_EXECUTION_TIME.labels(
            tool_name=tool_name,
            status=status
        ).observe(duration)
        
        # Store in history for analysis
        if tool_name not in self.metrics_history:
            self.metrics_history[tool_name] = []
        
        self.metrics_history[tool_name].append({
            'duration': duration,
            'status': status,
            'timestamp': datetime.now()
        })
        
        # Keep only last 100 entries per tool
        if len(self.metrics_history[tool_name]) > 100:
            self.metrics_history[tool_name] = self.metrics_history[tool_name][-100:]
    
    def update_active_sessions(self, count: int) -> None:
        """Update active sessions count"""
        ACTIVE_SESSIONS.set(count)
    
    def record_rag_retrieval(self, duration: float) -> None:
        """Record RAG document retrieval time"""
        RAG_RETRIEVAL_TIME.observe(duration)
    
    def record_llm_generation(self, duration: float) -> None:
        """Record LLM response generation time"""
        LLM_GENERATION_TIME.observe(duration)
    
    def record_vector_search(self, duration: float) -> None:
        """Record vector similarity search time"""
        VECTOR_SEARCH_TIME.observe(duration)
    
    def record_database_operation(
        self,
        operation: str,
        table: str,
        status: str = "success"
    ) -> None:
        """Record database operation"""
        DATABASE_OPERATIONS.labels(
            operation=operation,
            table=table,
            status=status
        ).inc()
    
    def update_system_metrics(self) -> None:
        """Update system resource metrics"""
        try:
            # Memory usage
            process = psutil.Process()
            memory_info = process.memory_info()
            MEMORY_USAGE.set(memory_info.rss)
            
            # CPU usage
            cpu_percent = process.cpu_percent()
            CPU_USAGE.set(cpu_percent)
            
            self.logger.debug(
                "System metrics updated",
                memory_mb=memory_info.rss / 1024 / 1024,
                cpu_percent=cpu_percent
            )
            
        except Exception as e:
            self.logger.error("Failed to update system metrics", error=str(e))
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary for monitoring dashboard"""
        uptime = time.time() - self.start_time
        
        try:
            active_sessions = ACTIVE_SESSIONS._value._value
        except AttributeError:
            active_sessions = 0
            
        try:
            total_requests = sum(REQUEST_COUNT._value.values()) if hasattr(REQUEST_COUNT, '_value') else 0
        except AttributeError:
            total_requests = 0
            
        try:
            memory_mb = MEMORY_USAGE._value._value / 1024 / 1024
        except AttributeError:
            memory_mb = 0
            
        try:
            cpu_percent = CPU_USAGE._value._value
        except AttributeError:
            cpu_percent = 0
        
        summary = {
            'uptime_seconds': uptime,
            'active_sessions': active_sessions,
            'total_requests': total_requests,
            'system_metrics': {
                'memory_mb': memory_mb,
                'cpu_percent': cpu_percent
            },
            'tool_performance': {}
        }
        
        # Add tool performance averages
        for tool_name, history in self.metrics_history.items():
            if history:
                recent_entries = history[-10:]  # Last 10 executions
                avg_duration = sum(entry['duration'] for entry in recent_entries) / len(recent_entries)
                success_rate = sum(1 for entry in recent_entries if entry['status'] == 'success') / len(recent_entries)
                
                summary['tool_performance'][tool_name] = {
                    'avg_duration_seconds': avg_duration,
                    'success_rate': success_rate,
                    'total_executions': len(history)
                }
        
        return summary
    
    def check_performance_thresholds(self) -> Dict[str, bool]:
        """Check if performance metrics exceed thresholds"""
        alerts = {}
        
        # Memory usage check (80% threshold)
        memory_usage_percent = (MEMORY_USAGE._value._value / (psutil.virtual_memory().total)) * 100
        alerts['high_memory_usage'] = memory_usage_percent > 80
        
        # CPU usage check (80% threshold)
        alerts['high_cpu_usage'] = CPU_USAGE._value._value > 80
        
        # Tool performance checks
        for tool_name, history in self.metrics_history.items():
            if history:
                recent_failures = sum(
                    1 for entry in history[-10:] 
                    if entry['status'] != 'success'
                )
                alerts[f'{tool_name}_high_failure_rate'] = recent_failures > 3
                
                recent_avg_duration = sum(
                    entry['duration'] for entry in history[-5:]
                ) / min(len(history), 5)
                alerts[f'{tool_name}_slow_response'] = recent_avg_duration > 2.0
        
        return alerts


# Global metrics collector instance
metrics_collector = MetricsCollector()


class PerformanceMonitor(LoggerMixin):
    """Context manager for monitoring function performance"""
    
    def __init__(self, operation_name: str, **context: Any):
        self.operation_name = operation_name
        self.context = context
        self.start_time: Optional[float] = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            
            # Record metric based on operation type
            if 'tool' in self.operation_name.lower():
                tool_name = self.context.get('tool_name', self.operation_name)
                status = 'error' if exc_type else 'success'
                metrics_collector.record_tool_execution(tool_name, duration, status)
            elif 'rag' in self.operation_name.lower():
                metrics_collector.record_rag_retrieval(duration)
            elif 'llm' in self.operation_name.lower():
                metrics_collector.record_llm_generation(duration)
            elif 'vector' in self.operation_name.lower():
                metrics_collector.record_vector_search(duration)
            
            self.logger.info(
                "Operation completed",
                operation=self.operation_name,
                duration=duration,
                success=exc_type is None,
                **self.context
            )