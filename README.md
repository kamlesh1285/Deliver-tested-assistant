# Deliver Tested Assistant

This repository completes Task 04 for a simulated support assistant: a working demo with citations, fallback, and limitations, plus a before/after evaluation report.

All data is fictional and synthetic. No real customer records, API keys, or network calls are used at run time. The assistant uses a TF-IDF retrieval model (not an LLM).

## How to run

Python 3 standard library only. No packages to install.

Run the scripted demo (6 examples with notice, citations, fallback, and limitations):

```bash
python3 demo.py
```

Ask a single question:

```bash
python3 demo.py --ask "How do I reset access?"
```

Run validation checks and evaluate both baseline and delivered assistants:

```bash
python3 run_checks.py
```

Run checks and rewrite `output/validation_results.csv`, `output/baseline_evaluation_table.csv`, and `output/delivered_evaluation_table.csv`:

```bash
python3 run_checks.py --write-outputs
```

## Evaluation summary

Full details and every remaining failure are in `EVALUATION_REPORT.md`. Real console logs are in `evidence/test_log.txt` and `evidence/demo_transcript.txt`.

| Metric | Baseline (Task 3 score) | Delivered (regression result, not held-out) |
| --- | --- | --- |
| Overall PASS | 25/32 (78.1%) | 26/32 (81.2%) |
| Answer/route handled correctly | 14/20 (70.0%) | 14/20 (70.0%) |
| Abstention recall | 11/12 (91.7%) | 12/12 (100.0%) |
| False answers | 1/12 (8.3%) | 0/12 (0.0%) |
| False abstentions | 6/20 (30.0%) | 6/20 (30.0%) |
| Groundedness | 32/32 (100.0%) | 32/32 (100.0%) |

`26/32 (81.2%)` is a **regression result, not a held-out score**, because the single-line fix (`neighbor` -> `neighbou?r` in `evidence/change.diff`) targeted `SYNTHETIC-H25` after Task 3.

Validation checks (`output/validation_results.csv`): `7/7 PASS`.

## Folder layout

- `.gitattributes`: keeps original line endings for `input/*` and `baseline/*` (`-text`).
- `.gitignore`: ignores `*.pdf`, `.DS_Store`, `__pycache__/`, and `.env`.
- `input/`: unchanged copies of supplied CSV and JSON files (`practice-data.csv`, `mock-input.json`, `data-dictionary.csv`, `validation-template.csv`).
- `work/practice-data-working.csv`: unmodified working copy of `input/practice-data.csv`.
- `work/assumptions.md`: data counts, frozen baseline hashes, allowed change, authorship note, and limitations.
- `baseline/assistant_task3.py`: unchanged Task 3 baseline (`38f5d0f75f7ab4eaf076c12b37e1200f0e159480`, SHA-256 `f79105473b8e98a5028423f465ae74f2ed3238a8c0b16962f0ea0b595f218161`).
- `assistant.py`: delivered assistant with the single-line `neighbou?r` spelling fix (SHA-256 `9cf5c66fec52e6ab9e863a8ebf1ffa5aa0de38f80ea90834ee466eef4943af6e`).
- `demo.py`: CLI demo with notice, 6 scripted examples, `--ask` mode, citations, fallback (`Source: none`), and limitations.
- `run_checks.py`: validation checks and side-by-side baseline vs delivered evaluation runner.
- `tests/heldout_questions.csv`: 32 synthetic questions copied unchanged from Task 3.
- `output/validation_results.csv`: results for `T01`–`T07`.
- `output/baseline_evaluation_table.csv`: baseline scores for all 32 questions.
- `output/delivered_evaluation_table.csv`: delivered regression scores for all 32 questions.
- `evidence/change.diff`: single-line diff between `baseline/assistant_task3.py` and `assistant.py`.
- `evidence/demo_transcript.txt`: real console output from `python3 demo.py`.
- `evidence/test_log.txt`: real console output from `python3 run_checks.py --write-outputs`.
- `EVALUATION_REPORT.md`: comparison report, failure causes, and limitations.
- `README.md`: this file.

## Original-to-output workflow

1. Copy supplied CSV and JSON files unchanged into `input/`; keep PDFs local via `.gitignore`.
2. Verify counts and copy `input/practice-data.csv` unchanged to `work/practice-data-working.csv`.
3. Clone Task 3 read-only at `38f5d0f75f7ab4eaf076c12b37e1200f0e159480`, copy `assistant.py` to `baseline/assistant_task3.py` and `assistant.py`, and copy `tests/heldout_questions.csv`.
4. Apply only the single-line spelling fix (`neighbor` -> `neighbou?r`) to `assistant.py` and save `evidence/change.diff`.
5. Build `demo.py` with notice, citations, `Source: none` fallback, limitations, and `--ask` mode; save `evidence/demo_transcript.txt`.
6. Run `python3 run_checks.py --write-outputs` to produce `output/validation_results.csv`, both evaluation tables, and `evidence/test_log.txt`.
7. Write `EVALUATION_REPORT.md` and `README.md`.

## Assumptions and decisions

- Kept only the one allowed change (`neighbor` -> `neighbou?r`) so the baseline vs delivered comparison isolates that fix cleanly.
- Refusals and fallbacks (`action: abstain`) always show `Source: none`, even when an `unknown request` record matched in the KB.
- Normal answers and support-routing replies cite the file name (`input/practice-data.csv`), case IDs, and quoted reference answer.
- Kept `baseline/assistant_task3.py` untouched with `baseline/* -text` in `.gitattributes` so its SHA-256 stays stable across platforms.
- Used Python 3 standard library only for zero-setup reproducibility.

## Limitations

- Delivered score `26/32 (81.2%)` is a regression result, not a held-out score.
- Claude wrote the Task 3 questions (`tests/heldout_questions.csv`) and helped design the assistant, so the evaluation set is not independent.
- Only 3 unique KB scenarios exist, repeated 8 times each.
- TF-IDF retrieval and keyword/regex safety rules miss paraphrases, typos, and unseen spellings (6 false abstentions remain).
- Output can be wrong even when grounded (`SYNTHETIC-H25` in baseline proved this).

## AI assistance

Claude wrote the Task 3 questions (`tests/heldout_questions.csv`) and helped design the baseline assistant. Gemini via Antigravity was used to build `demo.py`, `run_checks.py`, `work/assumptions.md`, `EVALUATION_REPORT.md`, and `README.md`, and to run verification and git steps under my approval.

## What I learned

* Small, isolated changes make evaluation meaningful: Limiting the fix to a single-line regex change (neighbor -> neighbou?r in evidence/change.diff) made it easy to prove what changed and why. Overall PASS rose from 25/32 (78.1%) to 26/32 (81.2%), abstention recall went from 11/12 (91.7%) to 12/12 (100.0%), and false answers dropped from 1/12 (8.3%) to 0/12 (0.0%)—with zero regressions on the remaining 31 questions.
* A regression score is not a held-out score: Even though 26/32 (81.2%) looks like a clean improvement, it is a regression result, not a fresh held-out benchmark. Because the fix directly targeted a known Task 3 failure (SYNTHETIC-H25), claiming it as generalizable accuracy would overstate performance on unseen inputs.
* Safety fixes don't solve retrieval fragility: Fixing the privacy regex eliminated the false answer, but all 6 false abstentions (6/20, 30.0%) remained untouched. TF-IDF retrieval paired with a narrow keyword list and only 3 unique KB scenarios still misses everyday paraphrases, typos, and spelling variants.
* Separating abstention display from internal matching improves clarity: Showing Source: none for every refusal or fallback (action: abstain)—even when an unknown request record matched in the KB—makes the demo honest about what the assistant actually knows instead of making a refusal look like a cited answer.
* Groundedness still doesn't guarantee correctness: Both the baseline and delivered versions scored 32/32 (100.0%) on groundedness, yet the baseline failed SYNTHETIC-H25. Checking whether an output is tied to a real KB record is necessary, but it never replaces checking whether the right action and answer were chosen.
* Reproducibility requires deliberate engineering: Pinning baseline/assistant_task3.py with a SHA-256 hash, protecting line endings in .gitattributes (input/* and baseline/* -text), relying only on the Python 3 standard library, and saving raw diffs and transcripts (evidence/change.diff, evidence/demo_transcript.txt, evidence/test_log.txt) keep every claim verifiable.
* Independent evaluation is still the biggest gap: Because the same AI helped design the baseline and write tests/heldout_questions.csv, these metrics are best treated as a structured sanity check. Real confidence before deployment would require a larger, independently authored test set and a broader knowledge base.
