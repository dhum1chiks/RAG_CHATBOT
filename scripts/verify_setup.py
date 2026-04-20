#!/usr/bin/env python3
"""
Verification script for Smart Farming Assistant setup
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def verify_imports():
    """Verify that all core modules can be imported"""
    print("Verifying imports...")
    
    try:
        from src.config.settings import settings
        print("✓ Settings module imported successfully")
        
        from src.core.logging import setup_logging, get_logger
        print("✓ Logging module imported successfully")
        
        from src.core.monitoring import metrics_collector
        print("✓ Monitoring module imported successfully")
        
        from src.models.data_models import UserProfile, DocumentChunk, WeatherData
        print("✓ Data models imported successfully")
        
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def verify_directories():
    """Verify that necessary directories exist or can be created"""
    print("\nVerifying directories...")
    
    try:
        from src.config.settings import settings
        settings.create_directories()
        
        required_dirs = [
            settings.vector_db_path,
            settings.documents_path,
            os.path.dirname(settings.log_file_path),
            os.path.dirname(settings.database_url.replace("sqlite:///", ""))
        ]
        
        for directory in required_dirs:
            if os.path.exists(directory):
                print(f"✓ Directory exists: {directory}")
            else:
                print(f"✗ Directory missing: {directory}")
                return False
        
        return True
    except Exception as e:
        print(f"✗ Directory verification error: {e}")
        return False

def verify_configuration():
    """Verify configuration settings"""
    print("\nVerifying configuration...")
    
    try:
        from src.config.settings import settings
        
        # Check basic settings
        assert settings.app_name == "Smart Farming Assistant"
        assert settings.chunk_size == 512
        assert settings.chunk_overlap == 50
        assert settings.max_concurrent_sessions == 10
        
        print("✓ Configuration settings are valid")
        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False

def verify_logging():
    """Verify logging setup"""
    print("\nVerifying logging...")
    
    try:
        from src.core.logging import setup_logging, get_logger
        
        setup_logging()
        logger = get_logger("test")
        logger.info("Test log message")
        
        print("✓ Logging setup successful")
        return True
    except Exception as e:
        print(f"✗ Logging error: {e}")
        return False

def verify_monitoring():
    """Verify monitoring setup"""
    print("\nVerifying monitoring...")
    
    try:
        from src.core.monitoring import metrics_collector
        
        # Test basic metrics
        metrics_collector.record_tool_execution("test_tool", 0.5, "success")
        metrics_collector.update_active_sessions(1)
        
        summary = metrics_collector.get_performance_summary()
        assert "uptime_seconds" in summary
        
        print("✓ Monitoring setup successful")
        return True
    except Exception as e:
        print(f"✗ Monitoring error: {e}")
        return False

def main():
    """Main verification function"""
    print("Smart Farming Assistant Setup Verification")
    print("=" * 50)
    
    checks = [
        verify_imports,
        verify_directories,
        verify_configuration,
        verify_logging,
        verify_monitoring
    ]
    
    passed = 0
    total = len(checks)
    
    for check in checks:
        if check():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Verification Results: {passed}/{total} checks passed")
    
    if passed == total:
        print("✓ All checks passed! Setup is complete.")
        return 0
    else:
        print("✗ Some checks failed. Please review the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())