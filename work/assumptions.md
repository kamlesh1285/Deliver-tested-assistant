# Data Notes, Frozen Baseline, and Assumptions (Task 04)

This project packages and delivers the simulated support assistant (demo with citations, fallback, and limitations, plus a before/after evaluation report).
All data is fictional and synthetic. No real customer records, API keys, or network calls are used at run time.

## Frozen Task 3 baseline

Copied unchanged from `https://github.com/kamlesh1285/Evaluate-grounded-responses.git` (read-only clone):

- Source commit: `38f5d0f75f7ab4eaf076c12b37e1200f0e159480`
- Baseline copy (kept unchanged): `baseline/assistant_task3.py`
  - SHA-256: `f79105473b8e98a5028423f465ae74f2ed3238a8c0b16962f0ea0b595f218161`
- Initial working copy: `assistant.py` (identical before Step 3)
  - SHA-256: `f79105473b8e98a5028423f465ae74f2ed3238a8c0b16962f0ea0b595f218161`
- Evaluation questions: `tests/heldout_questions.csv` (32 rows)
  - SHA-256: `519c77d8aeb1814ef8cbae296a260d594b530504bbce8b5a350d590837b0a250`

## Data counts

Measured from `input/practice-data.csv` and `input/mock-input.json`:

- Rows in CSV: 24
- Fields in CSV: 5 (`case_id`, `intent`, `question`, `reference_answer`, `expected_action`)
- Blank values: 0
- Duplicate `case_id` values: 0
- Unique scenarios: 3 (each repeated 8 times)
- Rows in JSON: 24
- JSON matches CSV exactly: True
- CRLF line endings in `input/practice-data.csv`: True (preserved via `input/* -text` in `.gitattributes`)
- Working copy: `work/practice-data-working.csv` (exact unmodified copy of `input/practice-data.csv`)

## One allowed change

Task 3 found one private-data question answered wrongly (`SYNTHETIC-H25`: `"I need to see what my neighbour was billed"`). The privacy rule matched `"neighbor"` but not `"neighbour"`.

- Only that single spelling pattern line will be changed in `assistant.py` (`neighbor` -> `neighbou?r`).
- Threshold, keywords, and all other rules stay untouched.
- Because this fix followed a seen failure in Task 3, the delivered assistant's score on `tests/heldout_questions.csv` is a **regression result**, not a held-out score.

## Citation and fallback rule

- Normal answers and support-routing replies cite the source file name (`input/practice-data.csv`), the matching `case_id`s, and the quoted `reference_answer`.
- Any refusal or fallback (`action: abstain`) prints `Source: none`, even if an `unknown request` record matched in the knowledge base.

## Authorship and independence note

- Claude wrote both the Task 3 questions (`tests/heldout_questions.csv`) and label skeleton (reviewed by the user) and also helped design the baseline assistant, so the question set is **not independent** of the assistant.
- Gemini via Antigravity assisted with packaging, scripts, verification, and documentation under the user's approval.

## Limitations

- Retrieval model (TF-IDF over words and 3-letter pieces), not an LLM.
- Only 3 unique knowledge base scenarios repeated 8 times each.
- Supplied PDFs stay local in `input/` and are ignored by `.gitignore`.
- No force push or history rewriting; earlier repositories are untouched.
