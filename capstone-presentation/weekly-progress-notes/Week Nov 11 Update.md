# Week Nov 11 – Progress Update

Nov 11–18, 2026 · @Aesha Gandhi

## Summary

This week has three threads: the amendment impact agent, merger extraction accuracy, and early research into temporal event tracking and knowledge graphs. Merger extraction is the main thread, because the downstream agents read merger records that have never been scored against verified answers.

## 1. Amendment impact agent

Prototype committed to the Evaluation branch (`agents/amendment_impact/`). When a later filing changes a corporate action, it works out what changed, whether it matters to holders, which clients it reaches, and drafts a notice for operations to approve. It covers tender offers, mergers and rights offerings.

* **Flow:** group filings into events, replay them in order to diff terms, triage each change into a tier, run hold-for-review checks, match simulated holders, fill a notice template with the supporting quotes.
* **Tiers:** action needed, needs review, informational, log only. A filing takes its most urgent change's tier.
* **A blank in an amendment never erases an earlier value.** The LLM only handles reworded descriptive text.
* **Status:** this week's work is evaluating it and tying it to the shared event store. Like the other agents, it reads ground-truth-style extraction output, so its results do not measure extraction accuracy.

## 2. Merger extraction (in progress)

**Where it stands.** Merger extraction currently has three disconnected pieces: a regex baseline (35 filings from 2020), a section-splitting experiment on 2026 filings, and He Jiang's zero-shot GLiNER pipeline (committed Nov 5). The GLiNER pipeline proposes evidence-linked spans but does not choose a final value. It uses the stock `gliner_medium-v2.1` model with no fine-tuning, and no accuracy has been measured.

**Correction to last week.** We reported that only 3 of the reference CSV's 71 accessions overlap with the screened archive. The Evaluation reference CSV now has 860 rows over 562 filings, and 600 filing texts are on disk, so merger extraction can be scored for the first time.

**Plan this week.**

* **Baseline.** Run the existing zero-shot GLiNER pipeline on the local filing texts and score it per field against the reference CSV.
* **Fine-tune GLiNER for mergers**, following the tender-offer recipe (ground-truth values converted to span labels, holdout split, training, evaluation on the same code path). Tender fine-tuning took micro-F1 from 0.22 to 0.51 on a 20-filing holdout.
  * First step is checking which CSV fields can be located verbatim in the filing text. Short spans (acquirer, target, identifiers, dates, cash amount) should train well.
  * Paraphrased fields (conditions, options, event status, consideration type) cannot be located in the text and need another approach.
  * Holdout is split by deal, so one deal's filings do not appear on both sides.
* **Ensemble approach.** Evaluate a hybrid: GLiNER (and rules) shortlist candidates and an LLM resolves the final value, as in the tender GLiNER + Qwen hybrid. This is aimed at the fields GLiNER cannot extract as spans.
* **Section-aware windows.** The current pipeline scores a few fixed 900-character windows per filing, which can miss terms in long proxies. Plan to focus on consideration, summary and conditions sections.

**Caveat.** The reference CSV is model-generated and every row is marked `candidate_not_verified`. Scores against it measure agreement with another model, not correctness. A sample of about 30–50 filings needs human review before any number is reported as accuracy.

## 3. Research: temporal event tracking and knowledge graphs

Early exploration. A single deal currently appears as many separate filings (425, S-4, DEFM14A, 8-K, amendments). The question is whether a deal-level timeline, with each term linked to its source filing and date, supports amendment tracking and cross-filing questions, and whether a knowledge graph (companies, securities and deals as entities; acquires, amends and supersedes as edges) adds value over the event store.

* Review how the current event store versions terms over time.
* Scope what a graph would answer that the event store cannot.
* Output: a short research note and a recommendation.

## Open items

* Run the merger baseline and report per-field scores.
* Human-review a sample of the merger reference CSV.
* Fine-tune GLiNER on merger spans and compare against the baseline and the ensemble.
* Confirm the cut-off and action-window assumptions with BNY (carried over).
* Decide how the agents' ground-truth inputs get replaced by pipeline output (carried over).
