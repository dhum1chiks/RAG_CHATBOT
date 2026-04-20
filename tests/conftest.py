"""
Pytest configuration and fixtures for Smart Farming Assistant tests
"""
import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from typing import Generator, AsyncGenerator

from src.config.settings import Settings


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for tests"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def test_settings(temp_dir: Path) -> Settings:
    """Create test settings with temporary directories"""
    return Settings(
        debug=True,
        database_url=f"sqlite:///{temp_dir}/test.db",
        vector_db_path=str(temp_dir / "vector_db"),
        documents_path=str(temp_dir / "documents"),
        log_file_path=str(temp_dir / "test.log"),
        llm_model_path=str(temp_dir / "test_model.gguf"),
        metrics_enabled=False,
        redis_url=None,
        openweather_api_key="test_key",
        commodity_api_key="test_key"
    )


@pytest.fixture
def sample_document_content() -> str:
    """Sample agricultural document content for testing"""
    return """
    Tomato Blight Disease Management
    
    Tomato blight is a common fungal disease that affects tomato plants.
    Early blight (Alternaria solani) and late blight (Phytophthora infestans)
    are the two main types of blight that affect tomatoes.
    
    Symptoms:
    - Brown spots on leaves
    - Yellowing of lower leaves
    - Dark lesions on stems
    
    Treatment:
    - Apply fungicide spray
    - Remove affected leaves
    - Improve air circulation
    - Avoid overhead watering
    
    Prevention:
    - Crop rotation
    - Resistant varieties
    - Proper spacing
    - Good sanitation practices
    """


@pytest.fixture
def sample_weather_data() -> dict:
    """Sample weather data for testing"""
    return {
        "location": "Iowa City, IA",
        "temperature": 22.5,
        "humidity": 65.0,
        "precipitation": 0.0,
        "wind_speed": 8.5,
        "conditions": "partly cloudy",
        "uv_index": 6.0,
        "pressure": 1013.25
    }


@pytest.fixture
def sample_price_data() -> dict:
    """Sample commodity price data for testing"""
    return {
        "commodity": "corn",
        "price": 5.85,
        "currency": "USD",
        "unit": "bushel",
        "market": "CBOT",
        "change_24h": 0.15,
        "change_percent": 2.6,
        "volume": 125000
    }


@pytest.fixture
def sample_soil_test() -> dict:
    """Sample soil test data for testing"""
    return {
        "ph": 6.5,
        "nitrogen": 25.0,
        "phosphorus": 45.0,
        "potassium": 180.0,
        "organic_matter": 3.2,
        "cec": 18.5,
        "location": "Field A"
    }