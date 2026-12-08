# Week Nov 4 – Progress Update

Nov 4–11, 2026 · @Aesha Gandhi

## Summary

Last week the three downstream agents we scoped on Oct 28 became working prototypes, and the extraction pipeline gained a merger entry point plus tracked tender-offer experiments. Pranshul built vendor reconciliation, Alex built the client briefing, and Kedar and He Jiang pushed extraction. All agents still read ground-truth-style data (StackAI extraction outputs or synthetic feeds), so their results do not measure extraction accuracy.

## 1. Client briefing agent (Alex)

Reads a client's holdings and writes a short, prioritized brief of relevant corporate actions. Every value links back to the SEC filing behind it.

* **Code does the exact parts; the LLM only writes sentences.** Event matching, per-position arithmetic, priority and deadlines are rules. Each LLM summary is checked (every number must appear in the record, no advice wording, correct tense) and gets one retry before falling back to a fixed template.
* **Priority order:** action needed, terms changed, new, recently closed, on the horizon.
* **Hold-for-review flags:** offering larger than the whole offering, conflicting dates, deadline moved earlier, missing client numbers, missing or unfound evidence quote.
* **Event store is point-in-time.** Later filings are invisible to an earlier brief.
* **Coverage:** rights offerings (96 filings, 37 events), mergers (562 filings, 461 events), tender offers (507 filings, 309 events).
* **Demo:** new My Brief, Holdings and Brief Review pages in the corporate-actions demo, plus a standalone HTML version that opens with a double click. Pranshul then reworked the client pages and added an ops-side client briefs view.
* **Evaluation:** rights-offering arithmetic is checked against a 500-record annotated answer key.

Caveats to state when we present it:

* Client positions are **simulated**, and most holdings were picked from companies with events, so the share of events touching a client is far higher than in a real account.
* Only **67 of 309 tender events** can match a position today, because the extracted ticker is often empty. Matching on CUSIP would raise this.
* BNY cut-off is an assumption (official deadline minus 3 weekdays, holidays ignored). Action needed means a cut-off within 14 days. Both need confirming with BNY.
* Positions are matched by ticker; BNY custody may use CUSIP or ISIN.
* Known gaps: an offering limit is lost once a later filing stops stating it, "terms changed" also covers terms stated for the first time, and approximate ratios are not flagged on the card.

## 2. Vendor reconciliation agent (Pranshul)

Compares vendor tender-offer data with terms extracted from SEC filings and raises discrepancy tickets with filing evidence for human review.

* **One adapter layer** maps two differently shaped vendor feeds (vendor A as CSV, vendor B as JSONL with UTC timestamps) to a common record.
* **Filing side** is one record per real offer, grouped by issuer, CUSIP and announce date, since the dataset's event ID is accession-based.
* **Compares** price, expiration date and CUSIP. Price is only compared where the filing has a numeric price (many issuer tenders price at net asset value).
* **Benign differences are not flagged:** name variants, number formats, date-format differences.
* **Test setup:** the vendor data is **synthetic**, generated from the tender-offers dataset with labeled injected errors (wrong price, stale price after an amendment, wrong expiration, stale extension, transposed CUSIP, missing values).
* **Result on the synthetic set:** 609 vendor records, all matched to a filing. Of 67 injected errors, 66 were flagged, 0 false positives (precision 1.00, recall 0.985). The one miss was a wrong price value (7 of 8 caught). Other types were caught in full: expiration 36/36, missing expiration 12/12, transposed CUSIP 7/7, missing price 4/4.
* **Demo:** new Vendor Reconciliation page in the ops view.

Caveat: this tests the adapter and comparison logic, not extraction quality or real vendor behavior. We have no real BNY or vendor data, so the near-perfect score should not be quoted as expected performance.

## 3. Extraction pipeline improvements

### Tender offers (Kedar)

Added an evaluation pipeline, GLiNER fine-tuning and evaluation scripts, MLflow experiment tracking, and an experiment ledger. Reported micro-F1 on core fields:

| Step | Scope | Micro-F1 |
| ---- | ----- | -------- |
| Baseline GLiNER | 100 filings | 0.13 |
| Core labels, preferred accession, ranking fixes | 20-filing holdout | 0.22 |
| Fine-tuned on ground-truth spans | 20-filing holdout | 0.40 |
| Passage-level fine-tune (medium model) | 20-filing holdout | 0.51 |
| Added settlement-date rules | 20-filing holdout | 0.53 |

* The fine-tuned model scored 0.40 on the full 182 ground-truth rows, matching its holdout score at the time.
* Confidence threshold made no difference between 0.25 and 0.55 for the final model.
* The holdout is only 20 filings, so treat these as directional.
* Docs added: tender ground-truth schema, sample extraction guide, MLflow guide, and an LLM API cost analysis for the cost-versus-accuracy argument.
* Most of these ledger runs date from Oct 12–29 and were committed to the branch on Nov 5.

### Mergers (He Jiang)

New merger GLiNER pipeline with its own entry point and tests. It reads saved SEC filing text and proposes evidence-linked spans: acquirer, target, cash consideration, stock ratio, vote/effective/election dates, conditions, status wording, security description and identifiers.

* Every span carries exact source offsets, score and a surrounding quote.
* Local run: all 691 screened filings, 20,292 candidate spans. That is a **candidate count, not accuracy**, since repeated party mentions create many spans.
* Canonical fields, consideration type and mandatory/voluntary stay null until reviewed. GLiNER does not reliably resolve relationships, conditional formulas or deal identity.
* The reference CSV is model-generated and unverified, and only 3 of its 71 accessions are in the screened archive, so no accuracy number is reported yet.

## Open items

* Confirm the cut-off and action-window assumptions with BNY.
* Raise tender-event match rate in the client briefing by matching on CUSIP.
* Get real or BNY-shaped vendor data, or a harder synthetic set, before claiming reconciliation performance.
* Obtain more merger filing texts and human-reviewed reference fields so merger extraction can be scored.
* Grow the tender holdout beyond 20 filings and add human review of a sample.
* Decide how the agents' ground-truth inputs get replaced by pipeline output.
