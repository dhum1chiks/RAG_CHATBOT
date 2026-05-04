# AgriRAG Evaluation Suite

This repository contains the automated evaluation suite for the AgriRAG conversational system.
It targets a running AgriRAG API instance and produces correctness and performance reports.

## Quick start

1. Start the AgriRAG backend and set the API key.
2. Update the config in `eval_config.yaml`.
3. Install dependencies and run the evaluation.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run_all.py --config eval_config.yaml
```

## Configuration

Edit `eval_config.yaml` to set:
- `api_base_url`: Base URL for the backend API
- `api_key`: Bearer token for protected endpoints
- `dataset_dir`: Path to datasets
- `agrirag_code_dir`: Optional local path to the AgriRAG codebase for direct tool and RAG context access

You can also override values with environment variables (see `eval/config.py`).

## Datasets

Datasets live under `eval/datasets/`:
- `dialogues.jsonl`: 10+ multi-turn conversations with rubrics
- `rag_ground_truth.json`: 20-30 queries with relevant chunk IDs
- `tool_calls.jsonl`: prompts and expected tool usage

## Reports

Reports are written to `reports/` as:
- JSON metrics (`report.json`)
- Markdown summary (`report.md`)

## Load testing

A Locust load test is provided in `eval/load/locustfile.py`.
Run it separately or enable it from `run_all.py` with `RUN_LOAD=1`.

```bash
RUN_LOAD=1 python run_all.py --config eval_config.yaml
```

## Notes

- For LLM-as-judge scoring, configure a judge model via environment variables.
- For RAGAS metrics, the evaluator needs access to contexts. If you set `agrirag_code_dir`,
  the evaluator will import and use `HybridRAG` locally to fetch contexts.
- If you cannot expose contexts, the RAGAS metrics are skipped and reported as `skipped`.
