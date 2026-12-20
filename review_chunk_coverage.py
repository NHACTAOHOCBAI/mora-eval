"""Trace labeled evidence spans through a saved run and its current local index."""

import argparse
import json
import re
import unicodedata
from pathlib import Path

from run_benchmark import http, local_url, read_capture


def words(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"\w+", value))


def contains(text, terms):
    haystack = f" {words(text)} "
    return all(f" {words(term)} " in haystack for term in terms)


def load_index(url, space, document_ids):
    endpoint = f"{local_url(url)}/collections/mora_chunks_openai_v1/points/scroll"
    payload = {
        "filter": {"must": [
            {"key": "space_id", "match": {"value": space}},
            {"key": "document_id", "match": {"any": sorted(document_ids)}},
        ]},
        "with_payload": ["chunk_id", "document_id", "page_number", "content"],
        "with_vector": False,
        "limit": 100,
    }
    chunks = []
    while True:
        _, response = http(endpoint, "POST", payload=payload)
        result = response["result"]
        chunks.extend(point["payload"] for point in result["points"])
        if result["next_page_offset"] is None:
            return chunks
        payload["offset"] = result["next_page_offset"]


def audit_span(span, doc, index, capture):
    pages = set(span["pages"])
    terms = span["terms"]
    candidates = {chunk["chunk_id"] for chunk in index if chunk["document_id"] == doc
                  and chunk["page_number"] in pages and contains(chunk["content"], terms)}
    stages = {}
    for name in ("dense_search", "sparse_search", "rrf_merge", "rerank", "context_selection"):
        steps = [step for step in capture["steps"] if step["name"] == name and "chunks" in step]
        stages[name] = [dict(chunkId=hit["chunkId"], rank=hit["rank"], task=step.get("taskIndex"))
                        for step in steps for hit in step["chunks"] if hit["chunkId"] in candidates
                        and (name != "context_selection" or hit.get("decision") == "rank")] if steps else None
    final_hits = [s["sourceId"] for s in capture.get("sources", []) if s["documentId"] == doc
                  and s["pageNumber"] in pages and contains(s["text"], terms)]
    if final_hits:
        status = "present_in_final_context"
    elif not candidates:
        status = "no_matching_index_chunk"
    elif stages["context_selection"]:
        status = "lost_after_selection"
    elif stages["rrf_merge"] and stages["context_selection"] is not None:
        status = "lost_at_rerank_or_top_k"
    elif (stages["dense_search"] or stages["sparse_search"]) and stages["rrf_merge"] is not None:
        status = "lost_at_fusion"
    elif stages["dense_search"] is not None and stages["sparse_search"] is not None:
        status = "no_matching_search_candidate"
    else:
        status = "insufficient_stage_trace"
    return dict(span=span, indexChunkIds=sorted(candidates), stages=stages,
                finalSourceIds=final_hits, status=status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--qdrant", default="http://127.0.0.1:6333")
    args = parser.parse_args()
    directory = args.directory
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    documents = report["documents"]
    rows = [json.loads(line) for line in (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines()]
    spaces = {row["spaceId"] for row in rows}
    if len(spaces) != 1 or not any(row["expected"].get("evidence_spans") for row in rows):
        parser.error("Expected one Space and cases labeled with evidence_spans.")
    index = load_index(args.qdrant, spaces.pop(), set(documents.values()))
    if {chunk["document_id"] for chunk in index} != set(documents.values()):
        parser.error("The current local index is missing documents from this run.")
    for row in rows:
        spans = row["expected"].get("evidence_spans", [])
        if spans:
            capture = read_capture(directory, row)
            print(json.dumps({"caseId": row["caseId"], "spans": [
                audit_span(span, documents[span["document"]], index, capture) for span in spans
            ]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
