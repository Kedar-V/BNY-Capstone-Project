"""Build a hand-check sheet for the merger ground-truth sample (mergers_sample.csv).

One row per record with the fields to verify (acquirer, target, merger subsidiary, cash
consideration, stock exchange ratio, effective date, CUSIP, ISIN), the strongest supporting
quote for each, automatic warning flags, and blank columns for the reviewer. Rows with the
most flags come first. The flags only point to likely mistakes; every row still needs a check.

    .venv/bin/python notebooks/evaluation/review_merger_gt_sample.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

OUTPUT = Path(__file__).resolve().parent / "data" / "merger_2026-01-01_2026-09-30"
SAMPLE = OUTPUT / "mergers_sample.csv"
REVIEW = OUTPUT / "mergers_sample_review.csv"

KEY_FIELDS = ["acquirer", "target", "merger_subsidiary", "cash_consideration",
              "stock_exchange_ratio", "effective_date"]
SUB_WORDS = re.compile(r"merger\s*sub|acquisition\s*sub|merger\s*co\b|mergerco|merger\s+corp", re.I)
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
WORDS = {str(i): w for i, w in enumerate(
    ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"])}


def blank(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or not str(value).strip()


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def quotes_for(passages: dict, field: str) -> list[str]:
    items = passages.get(field) or []
    items = sorted(items, key=lambda i: -(i or {}).get("relevance_score", 0) if isinstance(i, dict) else 0)
    return [str((i or {}).get("quote") or "") for i in items if isinstance(i, dict)]


def flags_for(row: pd.Series, passages: dict) -> list[str]:
    flags = []
    acquirer, target, sub = row.get("acquirer"), row.get("target"), row.get("merger_subsidiary")
    if not blank(acquirer):
        if SUB_WORDS.search(str(acquirer)) or (not blank(sub) and norm(acquirer) in norm(sub)):
            flags.append("acquirer looks like the merger subsidiary")
        if not blank(target) and norm(acquirer) == norm(target):
            flags.append("acquirer equals target")
    if not blank(target) and SUB_WORDS.search(str(target)):
        flags.append("target looks like a merger subsidiary")

    unverified = json.loads(row["evidence_unverified_fields"]) if not blank(row.get("evidence_unverified_fields")) else []
    unsupported = json.loads(row["date_fields_unsupported"]) if not blank(row.get("date_fields_unsupported")) else []
    for field in KEY_FIELDS:
        if blank(row.get(field)):
            continue
        if not quotes_for(passages, field):
            flags.append(f"{field}: no supporting quote")
        elif field in unverified:
            flags.append(f"{field}: quote not found in the filing")
    if "effective_date" in unsupported:
        flags.append("effective_date: date not in its quote")

    # Amounts and ratios: the number should appear in the field's own quotes.
    for field in ("cash_consideration", "stock_exchange_ratio"):
        value = row.get(field)
        if blank(value) or str(value).lower().startswith("no "):
            continue
        joined = " ".join(norm(q) for q in quotes_for(passages, field))
        numbers = NUMBER.findall(str(value))
        # Filings often spell small whole numbers out ("one PubCo ordinary share").
        spelled = [WORDS[n] for n in numbers if n in WORDS]
        if numbers and joined and not any(n in joined for n in numbers) \
                and not any(re.search(rf"\b{w}\b", joined) for w in spelled):
            flags.append(f"{field}: number not in its quote")

    if not blank(row.get("effective_date")) and str(row.get("event_status")) != "Completed":
        flags.append("effective_date set but event_status is not Completed")
    if str(row.get("event_status")) == "Completed" and blank(row.get("effective_date")):
        flags.append("Completed but no effective_date")

    kind = str(row.get("consideration_type") or "")
    cash, ratio = str(row.get("cash_consideration") or ""), str(row.get("stock_exchange_ratio") or "")
    if kind == "Cash" and ratio and not ratio.lower().startswith("no stock") and ratio != "nan":
        flags.append("Cash deal with a stock exchange ratio")
    if kind == "Stock" and cash and not cash.lower().startswith("no cash") and cash != "nan":
        flags.append("Stock deal with cash consideration")

    if not blank(row.get("cusip")) and ";" in str(row["cusip"]):
        flags.append("several CUSIPs in the filing: check which belongs to the target class")
    if not blank(row.get("security_identifiers_unverified")) and json.loads(row["security_identifiers_unverified"]):
        flags.append("model's identifier not found in the filing")
    return flags


def main() -> int:
    df = pd.read_csv(SAMPLE, dtype={"accession_number": str})
    rows = []
    for _, row in df.iterrows():
        try:
            passages = json.loads(row["passages"]) if not blank(row.get("passages")) else {}
        except json.JSONDecodeError:
            passages = {}
        flags = flags_for(row, passages)
        out = {
            "accession_number": row["accession_number"], "form": row.get("form"),
            "registrant_name": row.get("registrant_name"), "filing_index_url": row.get("filing_index_url"),
            "security_description": row.get("security_description"), "event_status": row.get("event_status"),
            "consideration_type": row.get("consideration_type"),
            "n_flags": len(flags), "flags": " | ".join(flags) or None,
        }
        for field in KEY_FIELDS:
            out[field] = row.get(field)
            quotes = quotes_for(passages, field)
            out[f"{field}_quote"] = quotes[0][:400] if quotes else None
        out["cusip"], out["isin"] = row.get("cusip"), row.get("isin")
        out["security_identifiers"] = row.get("security_identifiers")
        out.update({"reviewer": None, "all_key_fields_correct": None, "corrections": None, "notes": None})
        rows.append(out)
    review = pd.DataFrame(rows).sort_values(["n_flags", "accession_number"], ascending=[False, True])
    review.to_csv(REVIEW, index=False)
    flagged = review["flags"].dropna().str.split(r" \| ").explode()
    flagged = flagged.str.replace(r"^(\w+): ", r"\1: ", regex=True)
    print(f"{len(review)} records, {int((review['n_flags'] > 0).sum())} with at least one flag -> {REVIEW}")
    print(flagged.value_counts().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
