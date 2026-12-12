"""Prepare a dedicated local Space and run the Mora smoke suite."""

import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / "datasets/corpus_smoke_v1.json"
DATASET = ROOT / "datasets/golden_smoke_v1.jsonl"
PREPARED = ROOT / "results/prepared.json"
SPACE_MARKER = "Dedicated Mora benchmark smoke-v1"


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def local_url(value):
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Use a loopback URL for this local smoke test.")
    return value.rstrip("/")


def http(url, method="GET", *, token=None, payload=None, body=None, content_type=None, timeout=30):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        content_type = "application/json"
    if content_type:
        headers["Content-Type"] = content_type
    with urlopen(Request(url, body, headers, method=method), timeout=timeout) as response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


class Mora:
    def __init__(self, base, token):
        self.base = base
        self.token = token

    def call(self, path, method="GET", **kwargs):
        status, response = http(self.base + path, method, token=self.token, **kwargs)
        return status, response.get("result") if isinstance(response, dict) else None

    def upload(self, space_id, path):
        boundary = uuid4().hex
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="spaceId"\r\n\r\n{space_id}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            "Content-Type: application/pdf\r\n\r\n"
        ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        _, document = self.call("/api/documents/upload", "POST", body=body,
                                content_type=f"multipart/form-data; boundary={boundary}")
        return document["id"]


def load_inputs():
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    files = {}
    pages_by_key = {}
    for document in corpus["documents"]:
        path = (CORPUS.parent / document["path"]).resolve()
        if hashlib.sha256(path.read_bytes()).hexdigest() != document["sha256"]:
            raise ValueError(f"Corpus checksum changed for {path.name}")
        files[document["key"]] = path
        pages_by_key[document["key"]] = document["pages"]
    cases = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(cases) != 5 or len({case["id"] for case in cases}) != 5:
        raise ValueError("Expected exactly five distinct smoke cases.")
    for case in cases:
        if not isinstance(case.get("reference_answer"), str) or not case["reference_answer"].strip():
            raise ValueError(f"Missing reference_answer for {case['id']}")
        selected = case["selected_documents"]
        if len(selected) != 1 or selected[0] not in files:
            raise ValueError(f"Invalid document selection for {case['id']}")
        if not case["expected"]["evidence"]:
            raise ValueError(f"No evidence specified for {case['id']}")
        for evidence in case["expected"]["evidence"]:
            if (evidence["document"] not in selected or not evidence["pages"]
                    or any(type(page) is not int or not 1 <= page <= pages_by_key[evidence["document"]]
                           for page in evidence["pages"])):
                raise ValueError(f"Invalid evidence pages for {case['id']}")
    return files, cases


def prepared_documents(api, prepared):
    expected = set(prepared["documents"].values())
    retired = set(prepared.get("retiredDocuments", []))
    path = f"/api/spaces/{prepared['spaceId']}"
    try:
        _, space = api.call(path)
    except HTTPError as error:
        error.close()
        raise RuntimeError(f"GET {path} returned HTTP {error.code} while checking PDF status.") from None
    if space["description"] != SPACE_MARKER:
        raise ValueError("The target Space is not marked for the smoke test.")
    documents = {document["id"]: document for document in space["documents"]}
    if (not expected <= documents.keys() or documents.keys() - (expected | retired)
            or retired & expected
            or any(documents[doc_id]["status"] != "FAILED" for doc_id in retired & documents.keys())):
        raise RuntimeError("Space document IDs differ from the prepared corpus.")
    return {doc_id: documents[doc_id] for doc_id in expected}


def retry_failed(api, prepared, files):
    documents = prepared_documents(api, prepared)
    for key, document_id in list(prepared["documents"].items()):
        if documents[document_id]["status"] != "FAILED":
            continue
        replacement = api.upload(prepared["spaceId"], files[key])
        prepared["documents"][key] = replacement
        prepared.setdefault("retiredDocuments", []).append(document_id)
        write_json(PREPARED, prepared)
        print(f"Uploaded {files[key].name} again: {document_id} -> {replacement}.", flush=True)


def wait_ready(api, prepared, timeout):
    deadline = monotonic() + timeout
    previous = None
    while True:
        status = {doc_id: document["status"]
                  for doc_id, document in prepared_documents(api, prepared).items()}
        if status != previous:
            print(f"PDF status: {status}", flush=True)
            previous = status
        failed = [doc_id for doc_id, state in status.items() if state == "FAILED"]
        if failed:
            raise RuntimeError(
                f"PDF processing failed for document IDs {failed}. "
                "Use prepare --retry-failed to upload just the failed PDFs again."
            )
        if all(state == "READY" for state in status.values()):
            return
        if monotonic() >= deadline:
            raise RuntimeError(f"Corpus is still processing: {status}")
        sleep(3)


def prepare(api, files, timeout):
    _, space = api.call("/api/spaces", "POST", payload={"name": f"Mora smoke {uuid4().hex[:8]}",
                                                        "description": SPACE_MARKER})
    prepared = {"backend": api.base, "spaceId": space["id"], "documents": {},
                "corpusHash": hashlib.sha256(CORPUS.read_bytes()).hexdigest()}
    write_json(PREPARED, prepared)
    for key, path in files.items():
        prepared["documents"][key] = api.upload(space["id"], path)
        write_json(PREPARED, prepared)
    print(f"Space {space['id']} created. Waiting for the corpus PDFs to become READY.", flush=True)
    wait_ready(api, prepared, timeout)
    print(f"Corpus ready. Start AI with EVAL_SPACE_ID={space['id']} before running the suite.")


def load_prepared(api, files):
    prepared = json.loads(PREPARED.read_text(encoding="utf-8"))
    if (prepared["backend"] != api.base or prepared["documents"].keys() != files.keys()
            or prepared["corpusHash"] != hashlib.sha256(CORPUS.read_bytes()).hexdigest()):
        raise ValueError("The prepared Space does not match this backend and corpus.")
    return prepared


def ask_case(api, prepared, case, timeout):
    request_id = str(uuid4())
    row = {"caseId": case["id"], "requestId": request_id, "question": case["question"],
           "expected": case["expected"], "referenceAnswer": case["reference_answer"], "requiredPointsPass": None}
    started = monotonic()
    try:
        status, result = api.call("/api/chat/space", "POST", timeout=timeout, payload={
            "requestId": request_id, "spaceId": prepared["spaceId"], "question": case["question"],
            "history": case["history"],
            "documentIds": [prepared["documents"][key] for key in case["selected_documents"]],
        })
        row["httpStatus"] = status
        if not isinstance(result, dict) or not isinstance(result.get("answerFound"), bool):
            row["error"] = "InvalidChatResponse"
            return row
        row["answerFound"] = result["answerFound"]
        row["answer"] = result.get("answer")
        row["citations"] = result.get("citations") or []
        expected = {(prepared["documents"][item["document"]], page)
                    for item in case["expected"]["evidence"] for page in item["pages"]}
        cited = {(item.get("documentId"), item.get("pageNumber")) for item in row["citations"]}
        row["citationPass"] = bool(row["answerFound"] and cited == expected)
    except HTTPError as error:
        row.update(httpStatus=error.code, error="HTTPError")
        error.close()
    except (OSError, ValueError) as error:
        row["error"] = type(error).__name__
    finally:
        row["latencyMs"] = round((monotonic() - started) * 1000, 2)
    return row


def attach_trace(row, space_id, captures, phoenix, timeout):
    path = captures / f"{row['requestId']}.json"
    deadline = monotonic() + timeout
    while True:
        try:
            capture = json.loads(path.read_text(encoding="utf-8"))
            if capture["requestId"] != row["requestId"] or capture["spaceId"] != space_id:
                row["traceStatus"] = "capture_mismatch"
                return
            break
        except (FileNotFoundError, json.JSONDecodeError):
            if monotonic() >= deadline:
                row["traceStatus"] = "capture_missing"
                return
            sleep(.25)
        except (KeyError, OSError, TypeError):
            row["traceStatus"] = "capture_unreadable"
            return

    row["captureFile"] = str(path)
    row["outcome"] = capture.get("outcome")
    row["traceId"] = trace_id = capture.get("traceId")
    row["model"] = capture.get("model")
    row["retrievalEnabled"] = capture.get("retrievalEnabled")
    row["sourcePages"] = sorted({(source["documentId"], source["pageNumber"])
                                 for source in capture.get("sources", [])
                                 if type(source.get("documentId")) is int and type(source.get("pageNumber")) is int})
    if not isinstance(trace_id, str) or not re.fullmatch(r"[0-9a-f]{32}", trace_id):
        row["traceStatus"] = "trace_id_missing"
        return

    deadline = monotonic() + timeout
    query = urlencode({"trace_id": trace_id, "limit": 1})
    while True:
        try:
            _, result = http(f"{phoenix}/v1/projects/mora-smoke/spans?{query}", timeout=2)
            if any(span.get("context", {}).get("trace_id") == trace_id for span in result.get("data", [])):
                row["traceStatus"] = "matched"
                return
        except (OSError, ValueError):
            pass
        if monotonic() >= deadline:
            row["traceStatus"] = "phoenix_trace_missing"
            return
        sleep(.5)


def report(run_id, rows):
    manual_complete = all(isinstance(row.get("requiredPointsPass"), bool) for row in rows)
    return {
        "runId": run_id, "cases": len(rows),
        "datasetHash": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
        "corpusHash": hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
        "smokePassed": len(rows) == 5 and all(row.get("httpStatus") == 200 and not row.get("error")
                                             and row.get("traceStatus") == "matched" for row in rows),
        "tracesMatched": sum(row.get("traceStatus") == "matched" for row in rows),
        "correctCitationCases": sum(row.get("citationPass", False) for row in rows),
        "manualReviewComplete": manual_complete,
        "correctAnswerAndCitationCases": (
            sum(row["requiredPointsPass"] and row.get("citationPass", False) for row in rows)
            if manual_complete else None
        ),
    }


def save_run(directory, rows):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "samples.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8",
    )
    summary = report(directory.name, rows)
    write_json(directory / "report.json", summary)
    return summary


def run(api, files, cases, args):
    prepared = load_prepared(api, files)
    space_id = prepared["spaceId"]
    wait_ready(api, prepared, 0)
    phoenix = local_url(args.phoenix)
    api.call(f"/api/chat/space/{space_id}", "DELETE")
    directory = ROOT / "results" / uuid4().hex
    rows = []
    for case in cases:
        row = ask_case(api, prepared, case, args.chat_timeout)
        row["spaceId"] = space_id
        rows.append(row)
        save_run(directory, rows)
        print(f"{case['id']} {row['requestId']} ({row['latencyMs']} ms)", flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda row: attach_trace(row, space_id, args.captures, phoenix, args.trace_timeout), rows))
    summary = save_run(directory, rows)
    print(directory / "report.json")
    return 0 if summary["smokePassed"] else 1


def grade(args):
    directory = args.directory.resolve()
    rows = [json.loads(line) for line in (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines()]
    grades = json.loads(args.grades.read_text(encoding="utf-8"))
    if grades.keys() != {row["caseId"] for row in rows} or any(type(value) is not bool for value in grades.values()):
        raise ValueError("Provide one true/false grade per case ID.")
    for row in rows:
        row["requiredPointsPass"] = grades[row["caseId"]]
    save_run(directory, rows)
    print(directory / "report.json")
    return 0


def ragas_grade(args):
    return asyncio.run(ragas_grade_async(args))


async def ragas_grade_async(args):
    from openai import AsyncOpenAI

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY for the Ragas judge.")
    async with AsyncOpenAI(timeout=60, max_retries=2) as client:
        return await score_ragas_run(args, client)


async def score_ragas_run(args, client):
    from importlib.metadata import version
    from ragas.embeddings.base import embedding_factory
    from ragas.llms import llm_factory
    from ragas.metrics.collections import (
        AnswerRelevancy, ContextPrecisionWithReference, ContextRecall,
        Faithfulness,
    )

    directory = args.directory.resolve()
    rows = [json.loads(line) for line in (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    llm = llm_factory(args.judge_model, client=client)
    embeddings = embedding_factory("openai", model="text-embedding-3-small", client=client)
    metrics = {
        "faithfulness": (Faithfulness(llm=llm), ("response", "retrieved_contexts")),
        "answerRelevancy": (AnswerRelevancy(llm=llm, embeddings=embeddings), ("response",)),
        "contextPrecision": (ContextPrecisionWithReference(llm=llm), ("reference", "retrieved_contexts")),
        "contextRecall": (ContextRecall(llm=llm), ("reference", "retrieved_contexts")),
    }
    results = []
    for row in rows:
        result = {"caseId": row["caseId"], "requestId": row["requestId"], "metrics": {}}
        try:
            if not row.get("answerFound") or not row.get("answer"):
                result.update(status="skipped", reason="no_answer")
            else:
                path = row.get("captureFile")
                if not path:
                    raise ValueError("capture_missing")
                capture = json.loads(Path(path).read_text(encoding="utf-8"))
                if row.get("spaceId") is None:
                    raise ValueError("space_id_missing")
                if capture.get("requestId") != row["requestId"] or capture.get("spaceId") != row["spaceId"]:
                    raise ValueError("capture_mismatch")
                contexts = [s["text"] for s in capture.get("sources", []) if isinstance(s.get("text"), str) and s["text"].strip()]
                if not contexts:
                    result.update(status="skipped", reason="empty_context")
                else:
                    inputs = {"response": row["answer"], "retrieved_contexts": contexts, "reference": row.get("referenceAnswer")}
                    for name, (scorer, fields) in metrics.items():
                        if "reference" in fields and not inputs["reference"]:
                            result["metrics"][name] = {"status": "skipped", "reason": "missing_reference_answer"}
                            continue
                        try:
                            score = await scorer.ascore(user_input=row["question"], **{field: inputs[field] for field in fields})
                            result["metrics"][name] = {"status": "scored", "score": float(score.value)}
                        except Exception as error:
                            result["metrics"][name] = {"status": "error", "reason": type(error).__name__}
                    statuses = [value["status"] for value in result["metrics"].values()]
                    result["status"] = "error" if "error" in statuses else "scored"
        except Exception as error:
            result.update(status="error", reason=str(error) if isinstance(error, ValueError) and str(error) in ("capture_missing", "capture_mismatch", "space_id_missing") else type(error).__name__)
        results.append(result)
    aggregates = {}
    for name in metrics:
        scores = [r["metrics"][name]["score"] for r in results if r.get("metrics", {}).get(name, {}).get("status") == "scored"]
        aggregates[name] = {"mean": sum(scores) / len(scores) if scores else None, "scored": len(scores),
                            "errors": sum(r.get("metrics", {}).get(name, {}).get("status") == "error" for r in results),
                            "skipped": sum(r.get("metrics", {}).get(name, {}).get("status") == "skipped" for r in results)}
    summary = {"judgeModel": args.judge_model, "ragasVersion": version("ragas"), "total": len(results),
               "scored": sum(r["status"] == "scored" for r in results), "skipped": sum(r["status"] == "skipped" for r in results),
               "errors": sum(r["status"] == "error" for r in results), "metrics": aggregates}
    (directory / "ragas_samples.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8")
    write_json(directory / "ragas_report.json", summary)
    print(directory / "ragas_report.json")
    return int(summary["errors"] > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", default="http://127.0.0.1:8080")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate")
    prep = commands.add_parser("prepare")
    prep.add_argument("--timeout", type=int, default=1200)
    recovery = prep.add_mutually_exclusive_group()
    recovery.add_argument("--resume", action="store_true", help="Wait for PDFs in the saved Space without uploading again")
    recovery.add_argument("--retry-failed", action="store_true", help="Replace failed PDFs in the saved corpus")
    smoke = commands.add_parser("run")
    smoke.add_argument("--phoenix", default="http://127.0.0.1:6006")
    smoke.add_argument("--captures", type=Path, default=ROOT / "captures")
    smoke.add_argument("--chat-timeout", type=int, default=300)
    smoke.add_argument("--trace-timeout", type=int, default=15)
    review = commands.add_parser("grade")
    review.add_argument("directory", type=Path)
    review.add_argument("grades", type=Path)
    ragas = commands.add_parser("ragas")
    ragas.add_argument("directory", type=Path)
    ragas.add_argument("--judge-model", default="gpt-4o-mini")
    args = parser.parse_args()

    try:
        if args.command == "ragas":
            return ragas_grade(args)
        if args.command == "grade":
            return grade(args)
        files, cases = load_inputs()
        if args.command == "validate":
            print(f"Validated {len(files)} PDFs and {len(cases)} smoke cases.")
            return 0
        token = os.getenv("MORA_EVAL_TOKEN")
        if not token:
            raise ValueError("Set MORA_EVAL_TOKEN to a local Mora account token.")
        api = Mora(local_url(args.backend), token)
        if args.command == "prepare":
            if args.resume or args.retry_failed:
                prepared = load_prepared(api, files)
                if args.retry_failed:
                    retry_failed(api, prepared, files)
                wait_ready(api, prepared, args.timeout)
                print(f"Corpus ready. Start AI with EVAL_SPACE_ID={prepared['spaceId']} before running the suite.")
            else:
                prepare(api, files, args.timeout)
            return 0
        return run(api, files, cases, args)
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
