"""Pytest configuration and shared fixtures for the AgriRAG eval suite."""
from __future__ import annotations

from pathlib import Path
import pytest

from eval.config import load_config, EvalConfig
from eval.http_client import APIClient


@pytest.fixture(scope="session")
def config() -> EvalConfig:
    """Load eval config from the default yaml file (run tests from agri_rag_eval/)."""
    cfg_path = Path(__file__).parent.parent.parent / "eval_config.yaml"
    return load_config(cfg_path)


@pytest.fixture(scope="session")
def client(config: EvalConfig) -> APIClient:
    """Shared API client for the entire test session."""
    c = APIClient(config)
    yield c
    c.close()
