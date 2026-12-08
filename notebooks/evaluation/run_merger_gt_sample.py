"""Run the merger ground-truth extraction on a sample of filings, outside Jupyter.

Uses the prompt and helper functions from load_merger_filings.ipynb (sections 6, 8 and 9),
so the notebook stays the single source of the prompt. Writes the sample files only:
mergers_sample.csv, merger_sample_run_log.csv and merger_sample_raw_responses.jsonl.
mergers.csv is not touched.

The sample is drawn with the notebook's pick_sample (at least one filing per form) from the
filings that produced merger records in mergers.csv, plus any accessions passed with --include.
--extra appends a list of accessions after the draw (used for the targeted election-deadline
search hits, which the random draw rarely picks).
Rerunning resumes: filings logged as ok are skipped.

    .venv/bin/python notebooks/evaluation/run_merger_gt_sample.py --n 400 --workers 4
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTEBOOK = HERE / "load_merger_filings.ipynb"
OUTPUT = HERE / "data" / "merger_2026-01-01_2026-09-30"
RESULTS_PATH = OUTPUT / "mergers_sample.csv"
RUN_LOG_PATH = OUTPUT / "merger_sample_run_log.csv"
RAW_PATH = OUTPUT / "merger_sample_raw_responses.jsonl"
SAMPLE_PATH = OUTPUT / "merger_sample_accessions.txt"
METADATA_COLUMNS = [
    "action", "event_id", "filing_id", "accession_number", "form", "filing_date",
    "registrant_cik", "registrant_name", "filing_index_url", "document_count",
    "text_char_count", "text_byte_count", "text_size_mb", "input_hash",
    "status", "relevance", "input_coverage", "error",
]


def load_env(path: Path = ROOT / ".env") -> None:
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        key, sep, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        if sep and key in ("API_URL", "STACKAI_API_KEY"):
            os.environ[key] = value.strip().strip('"').strip("'")


def notebook_namespace() -> dict:
    """Run the notebook's definition cells: prompt, client, parser, derived fields, table builder."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    code = ["".join(c["source"]) for c in cells if c["cell_type"] == "code"]
    ns: dict = {"__name__": "merger_notebook", "pd": pd, "display": print}
    sys.path.insert(0, str(HERE))

    def run(src: str, only_defs: bool = False) -> None:
        tree = ast.parse(src)
        if only_defs:
            keep = (ast.Import, ast.ImportFrom, ast.FunctionDef)
            # Plain constants (e.g. EXTRA_FIELDS) and env lookups only; skip run-time state.
            simple = (ast.Constant, ast.List, ast.Dict, ast.Set, ast.Tuple, ast.Subscript)
            tree.body = [n for n in tree.body if isinstance(n, keep) or (
                isinstance(n, ast.Assign) and isinstance(n.value, simple)
            )]
        exec(compile(tree, str(NOTEBOOK), "exec"), ns)

    def find(marker: str) -> str:
        hits = [s for s in code if marker in s]
        assert len(hits) == 1, f"expected one cell containing {marker!r}, found {len(hits)}"
        return hits[0]

    run(find("prompt = '''"))
    run(find("def query("), only_defs=True)
    run(find("def parse_llm_json("), only_defs=True)
    run(find("def mandatory_voluntary("))
    run(find("def add_security_identifiers("))
    run(find("def build_mergers_df("), only_defs=True)
    return ns


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=400)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--include", default="0001193125-26-217125,0001829126-26-005923",
                   help="accessions always in the sample (default: the two SPAC redemption-deadline filings)")
    p.add_argument("--extra", type=Path, default=None,
                   help="file of accessions to add to the sample after the random draw, "
                        "e.g. the targeted election-deadline search hits")
    p.add_argument("--dry-run", action="store_true", help="draw the sample and stop before any LLM call")
    args = p.parse_args()

    load_env()
    ns = notebook_namespace()
    from linking_fields import load_search_metadata, now_utc, prompt_version  # noqa: E402

    filings = pd.read_json(OUTPUT / "filings.jsonl", lines=True, dtype={"accession_number": str})
    old = pd.read_csv(OUTPUT / "mergers.csv", dtype={"accession_number": str})

    # Metadata as in notebook section 3, with the loader-only columns taken from the earlier run.
    meta = filings.drop(columns="text").copy()
    meta["filing_id"] = meta["accession_number"]
    meta["event_id"] = meta["action"].astype(str) + "_" + meta["accession_number"]
    meta["text_char_count"] = filings["text"].fillna("").str.len()
    meta["text_byte_count"] = filings["text"].fillna("").map(lambda t: len(t.encode("utf-8")))
    meta["text_size_mb"] = (meta["text_byte_count"] / 1_000_000).round(3)
    extra = [c for c in METADATA_COLUMNS if c in old and c not in meta]
    meta = meta.merge(old.drop_duplicates("accession_number")[["accession_number", *extra]],
                      on="accession_number", how="left")
    meta = meta[[c for c in METADATA_COLUMNS if c in meta]]

    # The sample: notebook's pick_sample over filings that had merger records, plus --include.
    max_chars = 4_500_000
    lengths = filings["text"].fillna("").str.len()
    pool = filings[filings["accession_number"].isin(set(old["accession_number"]))]
    shuffled = pool[(lengths[pool.index] > 0) & (lengths[pool.index] <= max_chars)].sample(frac=1, random_state=args.seed)
    include = [a.strip() for a in args.include.split(",") if a.strip()]
    forced = shuffled[shuffled["accession_number"].isin(include)]
    one_per_form = shuffled.drop(forced.index).groupby("form", sort=True).head(1)
    rest = shuffled.drop(forced.index.union(one_per_form.index))
    sample = pd.concat([forced, one_per_form, rest]).head(args.n).sort_index()
    if args.extra is not None:
        wanted = {a.strip() for a in args.extra.read_text(encoding="utf-8").split() if a.strip()}
        fits = (lengths > 0) & (lengths <= max_chars)
        added = filings[filings["accession_number"].isin(wanted) & fits
                        & ~filings["accession_number"].isin(set(sample["accession_number"]))]
        print(f"--extra: {len(added)} filings added ({len(wanted)} listed; the rest are already "
              f"in the sample, not downloaded, or over {max_chars:,} characters)")
        sample = pd.concat([sample, added]).sort_index()
    missing = set(include) - set(sample["accession_number"])
    if missing:
        print(f"warning: --include accessions not in the pool: {sorted(missing)}")
    SAMPLE_PATH.write_text("\n".join(sample["accession_number"]) + "\n", encoding="utf-8")
    print(f"sample: {len(sample)} filings ({len(pool)} with earlier merger records in the random pool)")
    print(sample["form"].value_counts().to_string())
    if args.dry_run:
        return 0

    ns["metadata_for_results"] = meta
    ns["metadata_fields"] = [c for c in meta.columns if c != "accession_number"]
    ns["sec_tickers"] = ns["load_sec_tickers"](OUTPUT / "selected_filings.csv")
    ns["filing_text_by_accession"] = dict(zip(filings["accession_number"], filings["text"].fillna("")))
    ns["search_metadata"] = load_search_metadata(OUTPUT / "selected_filings.csv")
    prompt, version = ns["prompt"], prompt_version(ns["prompt"])
    print(f"prompt version {version}")

    # Resume from an earlier run of this prompt version.
    results, log = [], []
    if RUN_LOG_PATH.exists() and RUN_LOG_PATH.stat().st_size > 1:
        log = pd.read_csv(RUN_LOG_PATH, dtype={"accession_number": str}).fillna("").to_dict("records")
        log = [r for r in log if r.get("prompt_version") == version]
    if RESULTS_PATH.exists() and RESULTS_PATH.stat().st_size > 1:
        prev = pd.read_csv(RESULTS_PATH, dtype={"accession_number": str})
        if "prompt_version" in prev:
            results = prev[prev["prompt_version"] == version].to_dict("records")
    done = {r["accession_number"] for r in log if r.get("status") == "ok"}
    log = [r for r in log if r["accession_number"] in done]  # retry earlier errors
    results = [r for r in results if r["accession_number"] in done]
    todo = sample[~sample["accession_number"].isin(done)]
    print(f"{len(done)} already done, {len(todo)} to run")

    lock = threading.Lock()

    def save() -> None:
        ns["build_mergers_df"](results).to_csv(RESULTS_PATH, index=False)
        pd.DataFrame(log).to_csv(RUN_LOG_PATH, index=False)

    def work(index: int, row: pd.Series) -> dict:
        accession = row["accession_number"]
        entry = {"filing_index": index, "accession_number": accession, "form": row["form"],
                 "text_chars": len(row["text"]), "status": "pending", "records_returned": 0,
                 "error": "", "prompt_version": version}
        try:
            raw = ns["query"]({"in-0": row["text"], "in-1": prompt})["outputs"]["out-0"]
            with lock, RAW_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"accession_number": accession, "prompt_version": version, "output": raw}) + "\n")
            parsed = ns["parse_llm_json"](raw)
            if not isinstance(parsed, list):
                raise ValueError("LLM output was not a JSON array")
            stamp = now_utc()
            records = [{**item, "accession_number": accession, "prompt_version": version, "extracted_at": stamp}
                       for item in parsed]
            entry.update(status="ok", records_returned=len(parsed))
        except Exception as exc:  # logged and retried on the next run
            response = getattr(exc, "response", None)
            entry.update(status="error", error=(response.text[:1000] if response is not None else str(exc)))
            records = []
        with lock:
            results.extend(records)
            log.append(entry)
            save()
            print(f"[{len(log)}/{len(sample)}] {accession} {row['form']}: {entry['status']} "
                  f"{entry['records_returned'] or entry['error'][:160]}", flush=True)
        return entry

    with ThreadPoolExecutor(max_workers=args.workers) as pool_ex:
        futures = [pool_ex.submit(work, i, r) for i, r in todo.iterrows()]
        for _ in as_completed(futures):
            pass

    statuses = pd.DataFrame(log)["status"].value_counts().to_dict()
    print(f"done: {statuses}; {len(results)} records in {RESULTS_PATH}")
    return 0 if statuses.get("error", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
