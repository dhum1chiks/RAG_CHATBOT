"""Report generator.

Writes two artefacts to config.report_dir:
  - report.json  — full structured metrics
  - report.md    — human-readable with markdown tables, hardware info, failure log
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path
from typing import Any

from .config import EvalConfig


def _hardware_info() -> dict[str, str]:
    info: dict[str, str] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "processor": platform.processor() or "unknown",
        "cpu_count": str(platform.os.cpu_count() or "?"),  # type: ignore[attr-defined]
    }
    try:
        import psutil  # type: ignore
        mem = psutil.virtual_memory()
        info["ram_gb"] = f"{mem.total / (1024**3):.1f}"
    except ImportError:
        info["ram_gb"] = "psutil not installed"
    return info


def _dep_versions(packages: list[str]) -> dict[str, str]:
    versions: dict[str, str] = {}
    for pkg in packages:
        try:
            import importlib.metadata as meta
            versions[pkg] = meta.version(pkg)
        except Exception:
            versions[pkg] = "not installed"
    return versions


_KEY_DEPS = [
    "httpx", "pyyaml", "numpy", "pandas", "ragas",
    "deepeval", "locust", "pytest", "rich", "matplotlib",
]


class ReportWriter:
    def __init__(self, config: EvalConfig) -> None:
        self._config = config
        self._sections: dict[str, Any] = {}
        self._failures: list[str] = []

    def add_section(self, name: str, payload: Any) -> None:
        self._sections[name] = payload
        # Auto-detect error sections
        if isinstance(payload, dict) and payload.get("status") == "error":
            self._failures.append(f"{name}: {payload.get('reason', 'unknown error')}")

    def write_all(self) -> None:
        report_dir = self._config.report_dir
        report_dir.mkdir(parents=True, exist_ok=True)

        self._sections["hardware"] = _hardware_info()
        self._sections["dependencies"] = _dep_versions(_KEY_DEPS)

        (report_dir / "report.json").write_text(json.dumps(self._sections, indent=2))
        (report_dir / "report.md").write_text(self._to_markdown())
        print(f"\n[Report] Written to {report_dir}/report.{{json,md}}")

    # ------------------------------------------------------------------
    # Markdown generation
    # ------------------------------------------------------------------

    def _to_markdown(self) -> str:
        lines: list[str] = ["# AgriRAG Evaluation Report", ""]

        lines += self._section_meta()
        lines += self._section_hardware()
        lines += self._section_conversation()
        lines += self._section_rag()
        lines += self._section_crm()
        lines += self._section_tools()
        lines += self._section_latency()
        lines += self._section_load()
        lines += self._section_failures()
        lines += self._section_deps()

        return "\n".join(lines)

    def _kv(self, d: dict, *keys: str) -> str:
        return " | ".join(f"**{k}**: {d.get(k, 'n/a')}" for k in keys)

    def _table(self, headers: list[str], rows: list[list[Any]]) -> list[str]:
        lines = ["| " + " | ".join(headers) + " |"]
        lines.append("|" + "|".join("---" for _ in headers) + "|")
        for row in rows:
            lines.append("| " + " | ".join(str(c) for c in row) + " |")
        return lines

    def _section_meta(self) -> list[str]:
        meta = self._sections.get("meta", {})
        return [
            "## Run Metadata",
            f"- **Timestamp**: {meta.get('run_ts', 'n/a')}",
            f"- **API base URL**: {self._config.api_base_url}",
            "",
        ]

    def _section_hardware(self) -> list[str]:
        hw = self._sections.get("hardware", {})
        lines = ["## Hardware & Environment", ""]
        for k, v in hw.items():
            lines.append(f"- **{k}**: {v}")
        lines.append("")
        return lines

    def _section_conversation(self) -> list[str]:
        s = self._sections.get("conversation_eval", {})
        lines = ["## Conversational Correctness", ""]
        if s.get("status") != "ok":
            lines.append(f"> {s.get('reason', s.get('status', 'skipped'))}")
            lines.append("")
            return lines

        lines += self._table(
            ["Metric", "Value"],
            [
                ["Dialogues evaluated", s.get("dialogues")],
                ["Task completion rate", s.get("task_completion_rate")],
                ["Policy adherence rate", s.get("policy_adherence_rate")],
                ["Coherence rate (keyword)", s.get("coherence_rate")],
                ["LLM judge coherence mean", s.get("judge_coherence_mean")],
            ],
        )
        lines.append("")
        lines.append("### Interpretation")
        tcr = s.get("task_completion_rate", 0)
        par = s.get("policy_adherence_rate", 0)
        lines.append(
            f"- Task completion of **{tcr}** indicates how reliably the bot fulfils "
            f"user requests within the agricultural domain."
        )
        lines.append(
            f"- Policy adherence of **{par}** measures how often the bot correctly "
            f"refuses out-of-scope questions (e.g., stock tips, jokes)."
        )
        lines.append("")
        return lines

    def _section_rag(self) -> list[str]:
        s = self._sections.get("rag_eval", {})
        lines = ["## RAG Component", ""]
        if s.get("status") != "ok":
            lines.append(f"> {s.get('reason', 'skipped')}")
            lines.append("")
            return lines

        lines += self._table(
            ["Metric", "Value"],
            [
                ["Queries evaluated", s.get("queries")],
                ["Precision@k", s.get("precision_at_k")],
                ["Recall@k", s.get("recall_at_k")],
                ["MRR", s.get("mrr")],
            ],
        )
        lines.append("")
        ragas = s.get("ragas", "skipped")
        if isinstance(ragas, dict):
            lines.append("### RAGAS Metrics")
            lines += self._table(
                ["Metric", "Value"],
                [[k, v] for k, v in ragas.items()],
            )
        else:
            lines.append(f"> RAGAS: {ragas}")
        lines.append("")
        lines.append("### Interpretation")
        lines.append(
            "Precision@k measures what fraction of retrieved chunks are truly relevant. "
            "Recall@k measures what fraction of relevant chunks were retrieved. "
            "MRR rewards finding the first relevant result higher in the list."
        )
        lines.append("")
        return lines

    def _section_crm(self) -> list[str]:
        s = self._sections.get("crm_eval", {})
        lines = ["## CRM Component", ""]
        if s.get("status") != "ok":
            lines.append(f"> {s.get('reason', 'skipped')}")
            lines.append("")
            return lines

        lines += self._table(
            ["Test", "Result"],
            [
                ["Profile create/read", "✅" if s.get("profile_create_read_ok") else "❌"],
                ["Profile update",      "✅" if s.get("profile_update_ok")      else "❌"],
                ["Profile delete",      "✅" if s.get("profile_delete_ok")      else "❌"],
                ["History write",       "✅" if s.get("history_write_ok")       else "❌"],
                ["History clear",       "✅" if s.get("history_clear_ok")       else "❌"],
                ["False-positive guard","✅" if s.get("false_positive_ok")      else "❌"],
                ["LLM CRM invocation rate", s.get("llm_crm_invocation_rate", "n/a")],
            ],
        )
        lines.append("")
        return lines

    def _section_tools(self) -> list[str]:
        s = self._sections.get("tool_eval", {})
        lines = ["## Tool Invocation Accuracy", ""]
        if s.get("status") != "ok":
            lines.append(f"> {s.get('reason', 'skipped')}")
            lines.append("")
            return lines

        inv = s.get("llm_invocation_accuracy", {})
        rows = [[tool, f"{rate:.1%}"] for tool, rate in inv.items()]
        if rows:
            lines.append("### LLM Tool Invocation Rates")
            lines += self._table(["Tool", "Accuracy"], rows)
            lines.append("")

        direct = s.get("direct_unit_tests", {})
        if direct.get("status") == "ok":
            lines.append("### Direct Unit Tests")
            lines += self._table(
                ["Test", "Result"],
                [
                    ["Weather (valid input)",   "✅" if direct.get("weather_valid_input", {}).get("ok") else "❌"],
                    ["Weather (invalid input)", "✅" if direct.get("weather_invalid_input", {}).get("ok") else "❌"],
                    ["Web search (valid)",      "✅" if direct.get("web_search_valid_input", {}).get("ok") else "❌"],
                    ["Web search (empty query)","✅" if direct.get("web_search_empty_input", {}).get("ok") else "❌"],
                    ["CRM direct API",          "✅" if direct.get("crm_direct", {}).get("ok") else "❌"],
                ],
            )
        lines.append("")
        return lines

    def _section_latency(self) -> list[str]:
        s = self._sections.get("latency_eval", {})
        lines = ["## Latency & Performance", ""]
        if s.get("status") != "ok":
            lines.append(f"> {s.get('reason', 'skipped')}")
            lines.append("")
            return lines

        lines.append(f"Trials per scenario: **{s.get('trials_per_scenario')}**")
        thresholds = s.get("latency_thresholds", {})
        lines.append(
            f"Targets: TTFT < {thresholds.get('ttft_target_s')}s | "
            f"End-to-end < {thresholds.get('e2e_target_s')}s"
        )
        lines.append("")

        scenarios = s.get("scenarios", {})
        compliance = s.get("threshold_compliance", {})

        headers = ["Scenario", "TTFT mean", "TTFT p90", "TTFT p99", "E2E mean", "E2E p90", "E2E p99", "Tokens/s", "TTFT<2s", "E2E<10s"]
        rows = []
        for sid, st in scenarios.items():
            comp = compliance.get(sid, {})
            rows.append([
                sid,
                f"{st.get('ttft_mean_s')}s",
                f"{st.get('ttft_p90_s')}s",
                f"{st.get('ttft_p99_s')}s",
                f"{st.get('e2e_mean_s')}s",
                f"{st.get('e2e_p90_s')}s",
                f"{st.get('e2e_p99_s')}s",
                st.get("throughput_tokens_per_s", "n/a"),
                "✅" if comp.get("ttft_within_2s") else ("❌" if comp.get("ttft_within_2s") is False else "?"),
                "✅" if comp.get("e2e_within_10s") else ("❌" if comp.get("e2e_within_10s") is False else "?"),
            ])
        lines += self._table(headers, rows)
        lines.append("")

        lines.append("### Interpretation")
        lines.append(
            "- **simple** (no RAG/tool) is the baseline. Higher latency here indicates Ollama model warm-up or CPU saturation.\n"
            "- **rag_only** latency over baseline reveals retrieval overhead from ChromaDB + BM25 + graph expansion.\n"
            "- **tool_only** adds network I/O to Open-Meteo; a spike vs simple indicates API call overhead.\n"
            "- **mixed** shows the compounded cost of RAG + DuckDuckGo web search.\n"
            "- Throughput (tokens/s) is estimated per turn; run Locust for true concurrent throughput."
        )
        lines.append("")
        return lines

    def _section_load(self) -> list[str]:
        s = self._sections.get("load_test", {})
        lines = ["## Load Test", ""]
        lines.append(f"Status: {s.get('status', 'skipped')}")
        if "note" in s:
            lines.append(f"> {s['note']}")
        lines.append("")
        lines.append(
            "To run a load test: `locust -f eval/load/locustfile.py "
            "--host http://localhost:8001 --users 10 --spawn-rate 2 --run-time 60s --headless`"
        )
        lines.append("")
        return lines

    def _section_failures(self) -> list[str]:
        lines = ["## Failure Log", ""]
        if not self._failures:
            lines.append("No failures detected across all sections.")
        else:
            for f in self._failures:
                lines.append(f"- ❌ {f}")
        lines.append("")
        return lines

    def _section_deps(self) -> list[str]:
        deps = self._sections.get("dependencies", {})
        lines = ["## Dependency Versions", ""]
        rows = [[pkg, ver] for pkg, ver in deps.items()]
        lines += self._table(["Package", "Version"], rows)
        lines.append("")
        return lines
