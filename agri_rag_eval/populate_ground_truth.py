"""Populate rag_ground_truth.json with real chunk IDs from the live backend.

Usage (from agri_rag_eval/ directory):
    python populate_ground_truth.py [--config eval_config.yaml] [--dry-run]

For each query in rag_ground_truth.json that has an empty relevant_chunk_ids
list, this script:
  1. Calls /api/chat and extracts the returned graph_nodes (retrieved chunk IDs).
  2. Writes them back to the file as the annotated ground truth.

NOTE: This gives you an approximate ground truth based on what the system
actually retrieves. You should manually review and trim/extend these IDs
using your domain knowledge before treating them as authoritative ground truth.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.config import load_config
from eval.http_client import APIClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Populate RAG ground-truth chunk IDs")
    parser.add_argument("--config", default="eval_config.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Print IDs but don't write to file")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing non-empty IDs")
    args = parser.parse_args()

    config = load_config(Path(args.config))
    gt_path = config.dataset_dir / "rag_ground_truth.json"

    if not gt_path.exists():
        print(f"ERROR: {gt_path} not found")
        return

    data = json.loads(gt_path.read_text())
    queries = data.get("queries", [])
    client = APIClient(config)

    changed = 0
    for item in queries:
        existing = item.get("relevant_chunk_ids", [])
        if existing and not args.overwrite:
            print(f"  [{item['id']}] SKIP (already has {len(existing)} IDs)")
            continue

        query = item["query"]
        print(f"  [{item['id']}] Querying: {query!r} ...", end="", flush=True)
        try:
            resp = client.chat(query, session_id=f"gt_{item['id']}")
            chunk_ids = resp.get("graph_nodes", [])[:5]
            print(f" → {len(chunk_ids)} chunks")
            if not args.dry_run:
                item["relevant_chunk_ids"] = chunk_ids
                changed += 1
            else:
                print(f"    [dry-run] would set: {chunk_ids}")
        except Exception as exc:
            print(f" ERROR: {exc}")

    client.close()

    if not args.dry_run and changed:
        gt_path.write_text(json.dumps(data, indent=2))
        print(f"\n✅ Updated {changed} queries in {gt_path}")
        print("\n⚠  IMPORTANT: Review the chunk IDs manually before using as ground truth.")
        print("   The system retrieves these chunks for each query, but they may not all")
        print("   be truly relevant. Remove irrelevant ones and add any missed ones.")
    elif args.dry_run:
        print("\n[dry-run] No file written.")
    else:
        print("\nNo changes made (all queries already had IDs; use --overwrite to replace).")


if __name__ == "__main__":
    main()
