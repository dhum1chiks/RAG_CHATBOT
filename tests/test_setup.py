"""
Basic setup and configuration tests
"""
import pytest
import os
from pathlib import Path

from src.config.settings import Settings
from src.core.logging import setup_logging, get_logger
from src.core.monitoring import metrics_collector
from pydantic_settings import BaseSettings, SettingsConfigDict


def test_settings_creation(test_settings):
    """Test that settings can be created with test configuration"""
    assert test_settings.app_name == "Smart Farming Assistant"
    assert test_settings.debug is True
    assert test_settings.chunk_size == 512
    assert test_settings.chunk_overlap == 50


def test_directory_creation(test_settings, temp_dir):
    """Test that necessary directories are created"""
    test_settings.create_directories()
    
    # Check that directories exist
    assert Path(test_settings.vector_db_path).exists()
    assert Path(test_settings.documents_path).exists()
    assert Path(test_settings.log_file_path).parent.exists()


def test_logging_setup():
    """Test that logging can be set up without errors"""
    try:
        setup_logging()
        logger = get_logger("test")
        logger.info("Test log message")
        assert True
    except Exception as e:
        pytest.fail(f"Logging setup failed: {e}")


def test_metrics_collector():
    """Test that metrics collector can be initialized"""
    assert metrics_collector is not None
    
    # Test basic metric recording
    metrics_collector.record_tool_execution("test_tool", 0.5, "success")
    metrics_collector.update_active_sessions(1)
    
    summary = metrics_collector.get_performance_summary()
    assert "uptime_seconds" in summary
    assert "active_sessions" in summary


def test_environment_variables():
    """Test that environment variables are properly handled"""
    # Test with environment variable
    os.environ["TEST_VAR"] = "test_value"
    
    class TestSettings(BaseSettings):
        model_config = SettingsConfigDict(
            env_prefix="TEST_",
            case_sensitive=False
        )
        
        var: str = "default"
    
    settings = TestSettings()
    assert settings.var == "test_value"
    
    # Cleanup
    del os.environ["TEST_VAR"]


def test_project_structure():
    """Test that project structure is correctly set up"""
    required_dirs = [
        "src",
        "src/config", 
        "src/core",
        "src/rag",
        "src/tools",
        "src/conversation",
        "src/models",
        "tests"
    ]
    
    for dir_path in required_dirs:
        assert Path(dir_path).exists(), f"Directory {dir_path} should exist"
        assert Path(dir_path, "__init__.py").exists(), f"{dir_path}/__init__.py should exist"


def test_required_files():
    """Test that required configuration files exist"""
    required_files = [
        "requirements.txt",
        "main.py",
        ".env.example",
        "Dockerfile",
        "docker-compose.yml",
        "README.md"
    ]
    
    for file_path in required_files:
        assert Path(file_path).exists(), f"File {file_path} should exist"