"""Main evaluation runner.

Usage:
    python run_all.py [--config eval_config.yaml] [--trials N] [--skip-latency]

Runs all correctness and performance harnesses, then writes
reports/report.{json,md}.
"""
from __future__ import annotations

import argparse
import platform
import sys
import time
import traceback
from pathlib import Path

from eval.config import load_config
from eval.report import ReportWriter
from eval.harnesses.conversation_eval import run_conversation_eval
from eval.harnesses.rag_eval import run_rag_eval
from eval.harnesses.crm_eval import run_crm_eval
from eval.harnesses.tool_eval import run_tool_eval
from eval.harnesses.latency_eval import run_latency_eval
from eval.utils import now_ts


def _safe_run(name: str, fn, *args, **kwargs):
    """Run a harness, catching and logging any exception so the suite continues."""
    print(f"  → {name} ...", end="", flush=True)
    t0 = time.time()
    try:
        result = fn(*args, **kwargs)
        elapsed = round(time.time() - t0, 1)
        status = result.get("status", "ok") if isinstance(result, dict) else "ok"
        print(f" [{status}] ({elapsed}s)")
        return result
    except Exception:
        elapsed = round(time.time() - t0, 1)
        tb = traceback.format_exc()
        print(f" [ERROR] ({elapsed}s)")
        print(f"    {tb.splitlines()[-1]}")
        return {"status": "error", "reason": tb.splitlines()[-1][:200], "traceback": tb}


def _check_api(config) -> bool:
    """Verify the backend is reachable before running tests (uses stdlib only)."""
    import urllib.request
    try:
        urllib.request.urlopen(f"{config.api_base_url}/api/status", timeout=5)
        return True
    except Exception as exc:
        print(f"\n⚠ WARNING: Backend not reachable at {config.api_base_url}: {exc}")
        print("  Tests that require a live API will fail or be skipped.\n")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="AgriRAG Evaluation Suite")
    parser.add_argument("--config", default="eval_config.yaml", help="Path to eval_config.yaml")
    parser.add_argument("--trials", type=int, default=30, help="Latency trials per scenario (default: 30)")
    parser.add_argument("--skip-latency", action="store_true", help="Skip the latency benchmark")
    parser.add_argument("--skip-conv", action="store_true", help="Skip conversation eval")
    parser.add_argument("--load-test", action="store_true", help="Enable load test section")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    report = ReportWriter(config)

    print("=" * 60)
    print("AgriRAG Evaluation Suite")
    print(f"Config : {args.config}")
    print(f"API    : {config.api_base_url}")
    print(f"Started: {now_ts()}")
    print("=" * 60)

    report.add_section("meta", {
        "run_ts": now_ts(),
        "config_file": str(args.config),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
    })

    _check_api(config)

    print("\n[1/5] Conversational Correctness")
    if args.skip_conv:
        report.add_section("conversation_eval", {"status": "skipped", "reason": "--skip-conv flag"})
    else:
        report.add_section("conversation_eval", _safe_run("conversation_eval", run_conversation_eval, config))

    print("\n[2/5] RAG Component")
    report.add_section("rag_eval", _safe_run("rag_eval", run_rag_eval, config))

    print("\n[3/5] CRM Component")
    report.add_section("crm_eval", _safe_run("crm_eval", run_crm_eval, config))

    print("\n[4/5] Tool Invocation")
    report.add_section("tool_eval", _safe_run("tool_eval", run_tool_eval, config))

    print("\n[5/5] Latency & Performance")
    if args.skip_latency:
        report.add_section("latency_eval", {"status": "skipped", "reason": "--skip-latency flag"})
    else:
        report.add_section(
            "latency_eval",
            _safe_run("latency_eval", run_latency_eval, config, trials=args.trials),
        )

    # Load test section
    lt = config.load_test
    if lt.enabled or args.load_test:
        report.add_section("load_test", {
            "status": "configured",
            "users": lt.users,
            "spawn_rate": lt.spawn_rate,
            "duration_s": lt.duration_s,
            "note": (
                f"Run: locust -f eval/load/locustfile.py --host {lt.host} "
                f"--users {lt.users} --spawn-rate {lt.spawn_rate} "
                f"--run-time {lt.duration_s}s --headless"
            ),
        })
    else:
        report.add_section("load_test", {"status": "skipped", "reason": "Set load_test.enabled: true in config"})

    report.write_all()
    print(f"\nDone at {now_ts()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
