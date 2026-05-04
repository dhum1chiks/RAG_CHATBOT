from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import yaml


@dataclass
class LoadTestConfig:
    enabled: bool
    users: int
    spawn_rate: int
    duration_s: int
    host: str


@dataclass
class EvalConfig:
    api_base_url: str
    api_key: str
    request_timeout_s: int
    dataset_dir: Path
    agrirag_code_dir: Path | None
    judge_provider: str
    judge_model: str
    judge_api_key: str
    report_dir: Path
    load_test: LoadTestConfig


_ENV_MAP = {
    "AGRI_RAG_EVAL_API_BASE_URL": "api_base_url",
    "AGRI_RAG_EVAL_API_KEY": "api_key",
    "AGRI_RAG_EVAL_DATASET_DIR": "dataset_dir",
    "AGRI_RAG_EVAL_CODE_DIR": "agrirag_code_dir",
    "AGRI_RAG_EVAL_JUDGE_PROVIDER": "judge_provider",
    "AGRI_RAG_EVAL_JUDGE_MODEL": "judge_model",
    "AGRI_RAG_EVAL_JUDGE_API_KEY": "judge_api_key",
    "AGRI_RAG_EVAL_REPORT_DIR": "report_dir",
}


def _env_override(data: dict) -> dict:
    for env_key, cfg_key in _ENV_MAP.items():
        if env_key in os.environ:
            data[cfg_key] = os.environ[env_key]
    return data


def load_config(config_path: Path) -> EvalConfig:
    raw = yaml.safe_load(config_path.read_text())
    raw = _env_override(raw)

    dataset_dir = Path(raw["dataset_dir"]).expanduser().resolve()
    report_dir = Path(raw.get("report_dir", "reports")).expanduser().resolve()

    code_dir = raw.get("agrirag_code_dir") or ""
    code_dir = Path(code_dir).expanduser().resolve() if code_dir else None

    lt = raw.get("load_test", {})
    load_cfg = LoadTestConfig(
        enabled=bool(lt.get("enabled", False)),
        users=int(lt.get("users", 5)),
        spawn_rate=int(lt.get("spawn_rate", 1)),
        duration_s=int(lt.get("duration_s", 60)),
        host=str(lt.get("host", raw.get("api_base_url"))),
    )

    return EvalConfig(
        api_base_url=str(raw["api_base_url"]).rstrip("/"),
        api_key=str(raw["api_key"]),
        request_timeout_s=int(raw.get("request_timeout_s", 60)),
        dataset_dir=dataset_dir,
        agrirag_code_dir=code_dir,
        judge_provider=str(raw.get("judge_provider", "")),
        judge_model=str(raw.get("judge_model", "")),
        judge_api_key=str(raw.get("judge_api_key", "")),
        report_dir=report_dir,
        load_test=load_cfg,
    )
