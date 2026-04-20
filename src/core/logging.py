"""
Logging configuration for Smart Farming Assistant
"""
import logging
import logging.handlers
import structlog
import sys
from pathlib import Path
from typing import Any, Dict

from src.config.settings import settings


def setup_logging() -> None:
    """Configure structured logging for the application"""
    
    # Create logs directory if it doesn't exist
    log_path = Path(settings.log_file_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper()),
    )
    
    # Configure file handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        settings.log_file_path,
        maxBytes=settings.log_max_size_mb * 1024 * 1024,
        backupCount=settings.log_backup_count,
    )
    file_handler.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if not settings.debug 
            else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Add file handler to root logger
    root_logger = logging.getLogger()
    root_logger.addHandler(file_handler)


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


class LoggerMixin:
    """Mixin class to add logging capabilities to any class"""
    
    @property
    def logger(self) -> structlog.BoundLogger:
        """Get logger instance for this class"""
        return get_logger(self.__class__.__name__)


def log_function_call(func_name: str, **kwargs: Any) -> None:
    """Log function call with parameters"""
    logger = get_logger("function_calls")
    logger.info(
        "Function called",
        function=func_name,
        parameters=kwargs
    )


def log_performance_metric(
    metric_name: str,
    value: float,
    unit: str = "seconds",
    **context: Any
) -> None:
    """Log performance metrics"""
    logger = get_logger("performance")
    logger.info(
        "Performance metric",
        metric=metric_name,
        value=value,
        unit=unit,
        **context
    )


def log_security_event(
    event_type: str,
    session_id: str,
    details: Dict[str, Any]
) -> None:
    """Log security-related events"""
    logger = get_logger("security")
    logger.warning(
        "Security event",
        event_type=event_type,
        session_id=session_id,
        details=details
    )


def log_error(
    error: Exception,
    context: Dict[str, Any] = None
) -> None:
    """Log errors with context"""
    logger = get_logger("errors")
    logger.error(
        "Error occurred",
        error=str(error),
        error_type=type(error).__name__,
        context=context or {},
        exc_info=True
    )