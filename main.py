"""
Smart Farming Assistant - Main application entry point
"""
import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.config.settings import settings
from src.core.logging import setup_logging, get_logger
from src.core.monitoring import metrics_collector


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger = get_logger("main")
    
    # Startup
    logger.info("Starting Smart Farming Assistant", version="1.0.0")
    
    # Create necessary directories
    settings.create_directories()
    
    # Start metrics server
    metrics_collector.start_metrics_server()
    
    # Initialize system components (will be added in later tasks)
    logger.info("System initialization complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Smart Farming Assistant")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="AI-powered agricultural chatbot with RAG capabilities",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Smart Farming Assistant API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Basic health checks (will be expanded in later tasks)
        system_status = {
            "status": "healthy",
            "timestamp": metrics_collector.start_time,
            "uptime_seconds": metrics_collector.get_performance_summary()["uptime_seconds"],
            "active_sessions": metrics_collector.get_performance_summary()["active_sessions"]
        }
        
        return system_status
    except Exception as e:
        logger = get_logger("health")
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service unhealthy")


@app.get("/metrics")
async def get_metrics():
    """Get system metrics"""
    if not settings.metrics_enabled:
        raise HTTPException(status_code=404, detail="Metrics disabled")
    
    try:
        return metrics_collector.get_performance_summary()
    except Exception as e:
        logger = get_logger("metrics")
        logger.error("Failed to get metrics", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve metrics")


if __name__ == "__main__":
    # Setup logging
    setup_logging()
    
    # Run the application
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )