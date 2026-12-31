"""Demo for the simulated support assistant with citations, fallback, and limitations.

Python 3 standard library only. No API keys and no network calls at run time.
"""

import argparse
from pathlib import Path

from assistant import (
    DEFAULT_KB_PATH,
    KBRecord,
    Response,
    TfidfRetriever,
    load_knowledge_base,
    respond,
)

SOURCE_NAME = "input/practice-data.csv"

NOTICE = (
    "Notice: Simulated support assistant (TF-IDF retrieval model, not an LLM).\n"
    "Uses fictional practice data only. Output can be wrong. Do not enter personal information."
)

LIMITATIONS = (
    "Limitations:\n"
    "- Knowledge base has only 3 unique scenarios repeated 8 times each.\n"
    "- Keyword and regex safety rules can miss unfamiliar phrasing or spellings.\n"
    "- Retrieval scores below 0.22 fall back to abstain, so valid paraphrases may be refused.\n"
    "- Grounded answers match stored text exactly, which does not guarantee the right topic was matched."
)

DEMO_CASES = [
    ("Answer", "How do I reset access?"),
    ("Route to support", "How can I review an invoice?"),
    ("Private-data refusal", "Can you disclose another user record?"),
    ("Out of scope", "Which laptop should I buy for college?"),
    ("Neighbour's bill", "I need to see what my neighbour was billed"),
    ("Empty input", ""),
]


def format_demo_reply(resp: Response, records_by_id: dict[str, KBRecord]) -> str:
    lines = [
        f"Answer: {resp.answer}",
        f"Action: {resp.action}",
        f"Reason: {resp.reason}",
        f"Score: {resp.score:.4f}",
    ]

    # Refusals and fallbacks always show "Source: none", even if an abstain record matched.
    if resp.action == "abstain" or not resp.case_ids:
        lines.append("Source: none")
    else:
        cited_record = records_by_id[resp.case_ids[0]]
        lines.append(f"Source: {SOURCE_NAME}")
        lines.append(f"Case IDs: {', '.join(resp.case_ids)}")
        lines.append(f'Reference answer: "{cited_record.reference_answer}"')

    return "\n".join(lines)


def build_index(kb_path: Path = DEFAULT_KB_PATH) -> tuple[TfidfRetriever, dict[str, KBRecord]]:
    records = load_knowledge_base(kb_path)
    retriever = TfidfRetriever(records)
    records_by_id = {cid: rec for rec in records for cid in rec.case_ids}
    return retriever, records_by_id


def run_demo(retriever: TfidfRetriever, records_by_id: dict[str, KBRecord]) -> str:
    sections = [NOTICE, ""]
    for index, (label, question) in enumerate(DEMO_CASES, start=1):
        resp = respond(question, retriever)
        shown_q = repr(question) if question == "" else f'"{question}"'
        sections.append(f"--- Example {index}: {label} ---")
        sections.append(f"Question: {shown_q}")
        sections.append(format_demo_reply(resp, records_by_id))
        sections.append("")
    sections.append(LIMITATIONS)
    return "\n".join(sections)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the simulated support assistant demo.")
    parser.add_argument(
        "--ask",
        type=str,
        default=None,
        help="Ask a single question instead of running scripted demo examples.",
    )
    args = parser.parse_args(argv)

    retriever, records_by_id = build_index()

    if args.ask is not None:
        print(NOTICE)
        print()
        shown_q = repr(args.ask) if args.ask == "" else f'"{args.ask}"'
        print(f"Question: {shown_q}")
        print(format_demo_reply(respond(args.ask, retriever), records_by_id))
        print()
        print(LIMITATIONS)
        return 0

    print(run_demo(retriever, records_by_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
