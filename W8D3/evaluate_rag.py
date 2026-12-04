from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chromadb
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from W8D1 import app as rag  # noqa: E402

DATASET_PATH = Path(__file__).with_name("golden_dataset.json")
RESULTS_DIR = Path(__file__).with_name("results")
ABSTAIN_MARKERS = (rag.ABSTAIN_TEXT, "not_found", "لا توجد معلومات كافية", "مش لاقي معلومات")


def load_dataset() -> list[dict[str, Any]]:
    payload = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    questions = payload["questions"]
    if len(questions) != 20:
        raise ValueError(f"Expected 20 golden questions, found {len(questions)}")
    return questions


def initialize_pipeline() -> None:
    if not rag.DB_PATH.is_dir():
        raise FileNotFoundError(f"Chroma database not found: {rag.DB_PATH}")
    client = chromadb.PersistentClient(path=str(rag.DB_PATH))
    collection = client.get_collection(rag.COLLECTION_NAME)
    if collection.count() == 0:
        raise RuntimeError("The configured Chroma collection is empty")
    rag.app.state.chroma_client = client
    rag.app.state.collection = collection
    rag.app.state.collection_count = collection.count()
    rag.app.state.embedder = rag.TextEmbedding(model_name=rag.EMBED_MODEL)


def is_abstention(answer: str) -> bool:
    normalized = answer.strip().lower()
    return any(marker.lower() in normalized for marker in ABSTAIN_MARKERS)


def call_llm_judge(question: str, gold: str | None, answer: str, context: str) -> dict[str, str]:
    if not os.getenv("OLLAMA_URL"):
        endpoint = "http://127.0.0.1:11435/api/chat"
    else:
        endpoint = os.environ["OLLAMA_URL"]
    model = os.getenv("OLLAMA_MODEL", rag.OLLAMA_MODEL)
    prompt = f"""
أنت مقيّم مستقل لإجابة نظام RAG. قيّم اعتمادًا على السؤال والإجابة المرجعية والسياق والإجابة الناتجة فقط.
لو السؤال غير قابل للإجابة في المستند، الإجابة الصحيحة هي الامتناع الواضح عن الإجابة.
أعد JSON فقط بالمفاتيح:
correctness: واحدة من correct أو partial أو incorrect
faithfulness: واحدة من faithful أو partial أو unfaithful
reason: سبب مختصر بالعربية
question: {question}
gold_answer: {gold if gold is not None else "UNANSWERABLE"}
retrieved_context:
{context[:12000]}
generated_answer:
{answer}
"""
    response = requests.post(
        endpoint,
        json={
            "model": model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": "Return valid JSON only. Do not assume unsupported facts."},
                {"role": "user", "content": prompt},
            ],
            "options": {"temperature": 0, "num_predict": 180},
        },
        timeout=int(os.getenv("OLLAMA_TIMEOUT", "600")),
    )
    response.raise_for_status()
    content = response.json().get("message", {}).get("content", "{}")
    parsed = json.loads(content)
    allowed = {"correct", "partial", "incorrect"}
    faithfulness = {"faithful", "partial", "unfaithful"}
    return {
        "llm_correctness": parsed.get("correctness", "incorrect") if parsed.get("correctness") in allowed else "incorrect",
        "llm_faithfulness": parsed.get("faithfulness", "unfaithful") if parsed.get("faithfulness") in faithfulness else "unfaithful",
        "llm_reason": str(parsed.get("reason", "")),
    }


def run_configuration(questions: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
    rag.TOP_K = top_k
    rows: list[dict[str, Any]] = []
    for item in questions:
        hits = rag.retrieve(rag.app, item["question"])
        selected = hits[:top_k]
        expected_pages = set(item["source_pages"])
        retrieved_pages = [int(hit["page"]) for hit in selected]
        matched_pages = expected_pages.intersection(retrieved_pages)
        retrieval_hit = (expected_pages.issubset(set(retrieved_pages))) if item["answerable"] else None
        retrieval_page_recall = (len(matched_pages) / len(expected_pages)) if expected_pages else None
        context = "\n\n".join(
            f"[page={hit['page']} file={hit['file']}]\n{hit['text']}"
            for hit in selected
        )
        try:
            answer = rag.generate_answer(item["question"], selected) if selected else rag.ABSTAIN_TEXT
            generation_error = ""
        except Exception as exc:  # recorded as an evaluation failure, not hidden
            answer = ""
            generation_error = f"{type(exc).__name__}: {exc}"

        abstained = is_abstention(answer) if answer else False
        correct_idk = (not item["answerable"]) and abstained
        llm = call_llm_judge(item["question"], item["gold_answer"], answer, context) if not generation_error else {
            "llm_correctness": "incorrect", "llm_faithfulness": "unfaithful",
            "llm_reason": generation_error,
        }
        if not item["answerable"] and not abstained:
            failure_diagnosis = "abstention_failure"
        elif item["answerable"] and not retrieval_hit:
            failure_diagnosis = "retrieval_failure"
        elif item["answerable"] and retrieval_hit and llm["llm_correctness"] != "correct":
            failure_diagnosis = "generation_failure"
        else:
            failure_diagnosis = "no_obvious_failure"

        rows.append({
            "config": f"top_k_{top_k}",
            "top_k": top_k,
            "id": item["id"],
            "type": item["type"],
            "question": item["question"],
            "answerable": item["answerable"],
            "gold_answer": item["gold_answer"] or "",
            "gold_file": item["source_file"] or "",
            "gold_pages": ",".join(map(str, item["source_pages"])),
            "retrieved_pages": ",".join(map(str, retrieved_pages)),
            "retrieval_hit": retrieval_hit,
            "retrieval_page_recall": retrieval_page_recall,
            "failure_diagnosis": failure_diagnosis,
            "generated_answer": answer,
            "abstained": abstained,
            "correct_idk": correct_idk,
            "llm_correctness": llm["llm_correctness"],
            "llm_faithfulness": llm["llm_faithfulness"],
            "llm_reason": llm["llm_reason"],
            "generation_error": generation_error,
            "manual_correctness": "",
            "manual_faithfulness": "",
            "manual_notes": "",
        })
        # Persist completed rows immediately so an interrupted/slow local
        # evaluation does not lose all progress.
        checkpoint_path = RESULTS_DIR / f"checkpoint_top_k_{top_k}.csv"
        write_csv(rows, checkpoint_path)
        print(
            f"[{top_k=}] {item['id']} retrieval_hit={retrieval_hit} "
            f"abstained={abstained} checkpoint={checkpoint_path}",
            flush=True,
        )
    return rows


def summarize(rows: list[dict[str, Any]], top_k: int) -> dict[str, Any]:
    answerable = [row for row in rows if row["answerable"]]
    unanswerable = [row for row in rows if not row["answerable"]]
    hits = sum(bool(row["retrieval_hit"]) for row in answerable)
    correct_idk = sum(bool(row["correct_idk"]) for row in unanswerable)
    llm_correct = sum(row["llm_correctness"] == "correct" for row in rows)
    llm_faithful = sum(row["llm_faithfulness"] == "faithful" for row in rows)
    return {
        "config": f"top_k_{top_k}",
        "top_k": top_k,
        "questions": len(rows),
        "answerable_questions": len(answerable),
        "retrieval_hit_rate": round(hits / len(answerable), 4) if answerable else None,
        "retrieval_hits": hits,
        "correct_idk_rate": round(correct_idk / len(unanswerable), 4) if unanswerable else None,
        "correct_idk_count": correct_idk,
        "unanswerable_questions": len(unanswerable),
        "llm_correct_rate": round(llm_correct / len(rows), 4) if rows else None,
        "llm_faithfulness_rate": round(llm_faithful / len(rows), 4) if rows else None,
    }


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the PHANTOMS RAG pipeline against its 20-question golden set.")
    parser.add_argument("--top-k", default="3,5", help="Comma-separated top-k configurations; default: 3,5")
    parser.add_argument("--manual-labels", type=Path, help="Previously completed manual_review CSV")
    args = parser.parse_args()
    configurations = [int(value.strip()) for value in args.top_k.split(",") if value.strip()]
    if len(configurations) < 2 or any(value < 1 for value in configurations):
        parser.error("At least two positive top-k configurations are required.")

    questions = load_dataset()
    initialize_pipeline()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, Any]] = []
    summaries = []
    for top_k in configurations:
        rows = run_configuration(questions, top_k)
        all_rows.extend(rows)
        summaries.append(summarize(rows, top_k))

    human_agreement = None
    if args.manual_labels:
        labels_path = args.manual_labels.expanduser().resolve()
        with labels_path.open(newline="", encoding="utf-8-sig") as handle:
            labels = {(row["config"], row["id"]): row for row in csv.DictReader(handle)}
        compared = []
        for row in all_rows:
            human = labels.get((row["config"], row["id"]), {})
            row["manual_correctness"] = human.get("manual_correctness", "").strip().lower()
            row["manual_faithfulness"] = human.get("manual_faithfulness", "").strip().lower()
            row["manual_notes"] = human.get("manual_notes", "")
            if row["manual_correctness"] in {"correct", "partial", "incorrect"}:
                compared.append(row)
        agreement_count = sum(row["manual_correctness"] == row["llm_correctness"] for row in compared)
        human_agreement = {
            "labeled_answers": len(compared),
            "exact_agreement_count": agreement_count,
            "exact_agreement_rate": round(agreement_count / len(compared), 4) if compared else None,
        }

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    detail_path = RESULTS_DIR / f"evaluation_{stamp}.csv"
    summary_path = RESULTS_DIR / f"summary_{stamp}.json"
    review_path = RESULTS_DIR / f"manual_review_{stamp}.csv"
    write_csv(all_rows, detail_path)
    summary_path.write_text(json.dumps({
        "created_at": datetime.now(timezone.utc).isoformat(),
        "collection": rag.COLLECTION_NAME,
        "indexed_chunks": rag.app.state.collection_count,
        "embedding_model": rag.EMBED_MODEL,
        "llm_model": rag.OLLAMA_MODEL,
        "summaries": summaries,
        "human_vs_llm_exact_agreement": human_agreement,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(all_rows, review_path)

    if human_agreement is not None:
        print(f"\n[HUMAN vs LLM] exact agreement: {human_agreement['exact_agreement_count']}/{human_agreement['labeled_answers']} = {human_agreement['exact_agreement_rate']}")

    print("\n=== COMPARISON ===")
    print("| Config | Retrieval Hit Rate | Correct I don't know | LLM correct | LLM faithful |")
    print("|---|---:|---:|---:|---:|")
    for item in summaries:
        print(
            f"| top_k={item['top_k']} | {item['retrieval_hit_rate']} "
            f"({item['retrieval_hits']}/{item['answerable_questions']}) "
            f"| {item['correct_idk_rate']} ({item['correct_idk_count']}/{item['unanswerable_questions']}) "
            f"| {item['llm_correct_rate']} | {item['llm_faithfulness_rate']} |"
        )
    worst = sorted(
        [row for row in all_rows if row["failure_diagnosis"] != "no_obvious_failure"],
        key=lambda row: (row["failure_diagnosis"] == "generation_failure", row["retrieval_page_recall"] or 0),
    )[:3]
    print("\n=== TOP 3 FAILURE CANDIDATES (initial automatic triage) ===")
    for row in worst:
        print(f"- {row['config']} / {row['id']}: {row['failure_diagnosis']} | gold={row['gold_pages']} | retrieved={row['retrieved_pages']}")

    print(f"\n[RESULTS] {detail_path}")
    print(f"[SUMMARY] {summary_path}")
    print(f"[MANUAL REVIEW] {review_path}")
    print("[NOTE] املأ أعمدة manual_correctness وmanual_faithfulness وmanual_notes، ثم مرر الملف المكتمل باستخدام --manual-labels.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
