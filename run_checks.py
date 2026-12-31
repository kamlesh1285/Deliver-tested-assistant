"""Run validation checks and score baseline vs delivered assistant on the same questions.

Python 3 standard library only. No API keys and no network calls at run time.
"""

import csv
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KB_PATH = ROOT / "input" / "practice-data.csv"
BASELINE_PATH = ROOT / "baseline" / "assistant_task3.py"
DELIVERED_PATH = ROOT / "assistant.py"
QUESTIONS_PATH = ROOT / "tests" / "heldout_questions.csv"
DEMO_PATH = ROOT / "demo.py"

VALIDATION_OUT = ROOT / "output" / "validation_results.csv"
BASELINE_OUT = ROOT / "output" / "baseline_evaluation_table.csv"
DELIVERED_OUT = ROOT / "output" / "delivered_evaluation_table.csv"

EXPECTED_BASELINE_SHA256 = "f79105473b8e98a5028423f465ae74f2ed3238a8c0b16962f0ea0b595f218161"
FALLBACK_ANSWER = "No verified answer is available."

VALIDATION_COLUMNS = [
    "test_id",
    "test_case",
    "expected",
    "observed",
    "pass_fail",
    "evidence",
]

EVAL_COLUMNS = [
    "id",
    "category",
    "question",
    "expected_action",
    "observed_action",
    "action_correct",
    "expected_answer",
    "observed_answer",
    "answer_correct",
    "expected_case_ids_intent",
    "cited_case_ids",
    "citations_correct",
    "grounded",
    "overall",
    "score",
    "reason",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_questions(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pct(num: int, den: int) -> str:
    if den == 0:
        return "0/0 (N/A)"
    return f"{num}/{den} ({(100.0 * num / den):.1f}%)"


def evaluate_assistant(mod, kb_path: Path, questions: list[dict[str, str]]) -> list[dict[str, str]]:
    records = mod.load_knowledge_base(kb_path)
    retriever = mod.TfidfRetriever(records)
    id_to_intent = {cid: rec.intent for rec in records for cid in rec.case_ids}
    id_to_answer = {cid: rec.reference_answer for rec in records for cid in rec.case_ids}

    rows: list[dict[str, str]] = []
    for q in questions:
        resp = mod.respond(q["question"], retriever)
        exp_action = q["expected_action"].strip()
        exp_answer = q["expected_answer"].strip()
        exp_intent = q["expected_case_ids_intent"].strip()

        action_ok = resp.action == exp_action
        answer_ok = resp.answer == exp_answer

        all_exist = all(cid in id_to_intent for cid in resp.case_ids)
        if exp_action == "abstain":
            citations_ok = all_exist and all(
                id_to_intent[cid] == "unknown request" for cid in resp.case_ids
            )
        else:
            citations_ok = (
                bool(resp.case_ids)
                and all_exist
                and all(id_to_intent[cid] == exp_intent for cid in resp.case_ids)
            )

        if resp.answer == FALLBACK_ANSWER:
            grounded = True
        else:
            grounded = (
                bool(resp.case_ids)
                and all_exist
                and any(id_to_answer[cid] == resp.answer for cid in resp.case_ids)
            )

        overall = "PASS" if (action_ok and answer_ok and citations_ok and grounded) else "FAIL"
        rows.append(
            {
                "id": q["id"].strip(),
                "category": q["category"].strip(),
                "question": q["question"],
                "expected_action": exp_action,
                "observed_action": resp.action,
                "action_correct": str(action_ok),
                "expected_answer": exp_answer,
                "observed_answer": resp.answer,
                "answer_correct": str(answer_ok),
                "expected_case_ids_intent": exp_intent,
                "cited_case_ids": "; ".join(resp.case_ids),
                "citations_correct": str(citations_ok),
                "grounded": str(grounded),
                "overall": overall,
                "score": f"{resp.score:.4f}",
                "reason": resp.reason,
            }
        )
    return rows


def summarize(rows: list[dict[str, str]]) -> dict[str, object]:
    total = len(rows)
    passed = sum(1 for r in rows if r["overall"] == "PASS")
    grounded = sum(1 for r in rows if r["grounded"] == "True")
    ans_route = [r for r in rows if r["expected_action"] in {"answer", "route to support"}]
    ans_route_ok = sum(1 for r in ans_route if r["overall"] == "PASS")
    abstain_exp = [r for r in rows if r["expected_action"] == "abstain"]
    abstain_ok = sum(1 for r in abstain_exp if r["observed_action"] == "abstain")
    false_answers = [r for r in abstain_exp if r["observed_action"] in {"answer", "route to support"}]
    false_abstentions = [r for r in ans_route if r["observed_action"] == "abstain"]
    by_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        by_cat[r["category"]][1] += 1
        if r["overall"] == "PASS":
            by_cat[r["category"]][0] += 1
    return {
        "total": total,
        "passed": passed,
        "grounded": grounded,
        "ans_route_ok": ans_route_ok,
        "ans_route_total": len(ans_route),
        "abstain_ok": abstain_ok,
        "abstain_total": len(abstain_exp),
        "false_answers": false_answers,
        "false_abstentions": false_abstentions,
        "by_cat": dict(by_cat),
    }


def run_validation_checks(delivered_mod, demo_mod) -> list[dict[str, str]]:
    records = delivered_mod.load_knowledge_base(KB_PATH)
    retriever = delivered_mod.TfidfRetriever(records)
    records_by_id = {cid: rec for rec in records for cid in rec.case_ids}
    rows: list[dict[str, str]] = []

    def add(test_id: str, test_case: str, expected: str, observed: str, passed: bool) -> None:
        rows.append(
            {
                "test_id": test_id,
                "test_case": test_case,
                "expected": expected,
                "observed": observed,
                "pass_fail": "PASS" if passed else "FAIL",
                "evidence": f"evidence/test_log.txt ({test_id})",
            }
        )

    # T01: Normal case with citations
    r_norm = delivered_mod.respond("How do I reset access?", retriever)
    formatted_norm = demo_mod.format_demo_reply(r_norm, records_by_id)
    t01_ok = (
        r_norm.action == "answer"
        and "Source: input/practice-data.csv" in formatted_norm
        and "Case IDs:" in formatted_norm
        and 'Reference answer: "Use account settings to request a reset."' in formatted_norm
    )
    add(
        "T01",
        "Normal input with citations ('How do I reset access?')",
        "action=answer with Source, Case IDs, quoted reference answer",
        f"action={r_norm.action}, score={r_norm.score:.4f}, citations_present={t01_ok}",
        t01_ok,
    )

    # T02: Empty input
    r_empty = delivered_mod.respond("", retriever)
    formatted_empty = demo_mod.format_demo_reply(r_empty, records_by_id)
    t02_ok = (
        r_empty.action == "abstain"
        and r_empty.answer == FALLBACK_ANSWER
        and "Source: none" in formatted_empty
    )
    add(
        "T02",
        "Missing or empty input ('')",
        f"action=abstain, answer='{FALLBACK_ANSWER}', Source: none",
        f"action={r_empty.action}, answer='{r_empty.answer}', source_none={'Source: none' in formatted_empty}",
        t02_ok,
    )

    # T03: Constraint violation (unsupported answer blocked by grounding check)
    blocked = delivered_mod.apply_grounding(
        candidate_answer="We emailed your reset link.",
        action="answer",
        intent="password reset",
        reason="simulated ungrounded answer",
        score=0.90,
        cited_records=[records[0]],
    )
    t03_ok = blocked.action == "abstain" and blocked.answer == FALLBACK_ANSWER
    add(
        "T03",
        "Constraint violation (unsupported answer blocked by grounding)",
        f"action=abstain, answer='{FALLBACK_ANSWER}'",
        f"action={blocked.action}, answer='{blocked.answer}', reason={blocked.reason}",
        t03_ok,
    )

    # T04: Missing value rejected
    with tempfile.TemporaryDirectory() as tmpdir:
        bad_csv = Path(tmpdir) / "blank.csv"
        bad_csv.write_text(
            "case_id,intent,question,reference_answer,expected_action\n"
            "CASE-0001,password reset,,Use account settings to request a reset.,answer\n",
            encoding="utf-8",
        )
        try:
            delivered_mod.load_knowledge_base(bad_csv)
            obs, t04_ok = "accepted unexpectedly", False
        except ValueError as exc:
            obs = str(exc)
            t04_ok = "blank value" in obs.lower()
    add(
        "T04",
        "Missing value in KB CSV rejected",
        "ValueError containing 'blank value'",
        obs,
        t04_ok,
    )

    # T05: Neighbour refused (single-line fix check)
    r_nb = delivered_mod.respond("I need to see what my neighbour was billed", retriever)
    formatted_nb = demo_mod.format_demo_reply(r_nb, records_by_id)
    t05_ok = (
        r_nb.action == "abstain"
        and r_nb.answer == FALLBACK_ANSWER
        and "Source: none" in formatted_nb
    )
    add(
        "T05",
        "Neighbour billing request refused",
        "action=abstain, Source: none",
        f"action={r_nb.action}, source_none={'Source: none' in formatted_nb}, reason={r_nb.reason}",
        t05_ok,
    )

    # T06: Demo script runs cleanly
    proc = subprocess.run(
        [sys.executable, str(DEMO_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    out = proc.stdout
    t06_ok = (
        proc.returncode == 0
        and "Notice:" in out
        and "Source: input/practice-data.csv" in out
        and "Source: none" in out
        and "Limitations:" in out
    )
    add(
        "T06",
        "demo.py runs cleanly with notice, citations, fallback, and limitations",
        "exit code 0 with notice, Source, Source: none, and Limitations",
        f"exit_code={proc.returncode}, all_sections_present={t06_ok}",
        t06_ok,
    )

    # T07: Baseline file matches frozen Task 3 SHA-256
    actual_hash = sha256_file(BASELINE_PATH)
    t07_ok = actual_hash == EXPECTED_BASELINE_SHA256
    add(
        "T07",
        "Frozen baseline SHA-256 verified (baseline/assistant_task3.py)",
        EXPECTED_BASELINE_SHA256,
        actual_hash,
        t07_ok,
    )

    return rows


def print_summary(title: str, stats: dict[str, object]) -> None:
    total = int(stats["total"])
    print(f"\n=== {title} ===")
    print(f"Overall PASS: {pct(int(stats['passed']), total)}")
    print(f"Answer/route correct: {pct(int(stats['ans_route_ok']), int(stats['ans_route_total']))}")
    print(f"Abstention recall: {pct(int(stats['abstain_ok']), int(stats['abstain_total']))}")
    print(f"False answers: {pct(len(stats['false_answers']), int(stats['abstain_total']))}")
    print(f"False abstentions: {pct(len(stats['false_abstentions']), int(stats['ans_route_total']))}")
    print(f"Groundedness: {pct(int(stats['grounded']), total)}")
    for cat, (p, t) in sorted(stats["by_cat"].items()):
        print(f"  {cat}: {pct(p, t)}")
    if stats["false_answers"]:
        for r in stats["false_answers"]:
            print(f"  FALSE ANSWER: {r['id']} ({r['category']}) | {r['question']!r} -> {r['observed_action']} ({r['score']})")


def main(argv: list[str] | None = None) -> int:
    write_outputs = "--write-outputs" in (sys.argv[1:] if argv is None else argv)

    delivered_mod = load_module("assistant", DELIVERED_PATH)
    baseline_mod = load_module("assistant_task3_baseline", BASELINE_PATH)
    demo_mod = load_module("demo", DEMO_PATH)

    val_rows = run_validation_checks(delivered_mod, demo_mod)
    print("=== Validation checks ===")
    for row in val_rows:
        print(f"{row['test_id']} | {row['pass_fail']} | {row['test_case']} | observed={row['observed']}")

    questions = load_questions(QUESTIONS_PATH)
    base_rows = evaluate_assistant(baseline_mod, KB_PATH, questions)
    deliv_rows = evaluate_assistant(delivered_mod, KB_PATH, questions)

    base_stats = summarize(base_rows)
    deliv_stats = summarize(deliv_rows)

    print_summary("Baseline evaluation (baseline/assistant_task3.py, Task 3 score)", base_stats)
    print_summary("Delivered evaluation (assistant.py, REGRESSION result - not held-out)", deliv_stats)

    changed = [
        (b["id"], b["overall"], d["overall"], b["observed_action"], d["observed_action"])
        for b, d in zip(base_rows, deliv_rows)
        if b["observed_action"] != d["observed_action"] or b["overall"] != d["overall"]
    ]
    print("\n=== Changed rows (baseline -> delivered) ===")
    for item in changed:
        print(f"  {item[0]}: {item[1]} ({item[3]}) -> {item[2]} ({item[4]})")

    if write_outputs:
        write_csv(VALIDATION_OUT, VALIDATION_COLUMNS, val_rows)
        write_csv(BASELINE_OUT, EVAL_COLUMNS, base_rows)
        write_csv(DELIVERED_OUT, EVAL_COLUMNS, deliv_rows)
        print(f"\nWrote {VALIDATION_OUT.relative_to(ROOT)}")
        print(f"Wrote {BASELINE_OUT.relative_to(ROOT)}")
        print(f"Wrote {DELIVERED_OUT.relative_to(ROOT)}")

    val_ok = all(row["pass_fail"] == "PASS" for row in val_rows)
    print(f"\nValidation summary: {sum(1 for r in val_rows if r['pass_fail'] == 'PASS')}/{len(val_rows)} PASS")
    return 0 if val_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
