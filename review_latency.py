"""Summarize latency and retry outcomes from a saved benchmark run."""

import argparse
import json
from pathlib import Path
from statistics import median

from run_benchmark import read_capture


def context_decisions(steps, sources):
    final_ids = {source.get("chunkId") for source in sources if source.get("chunkId")}
    reranks = {(step.get("round"), step.get("taskIndex")): step for step in steps if step["name"] == "rerank"}
    decisions = []
    for step in steps:
        if step["name"] != "context_selection" or "chunks" not in step:
            continue
        key = (step.get("round"), step.get("taskIndex"))
        ranked = reranks.get(key, {}).get("chunks")
        limit = step.get("limit")
        top = sorted(ranked, key=lambda chunk: chunk["rank"])[:limit] if ranked is not None and limit else None
        retained = [
            dict(chunk, inFinalSources=(chunk["chunkId"] in final_ids if final_ids else None))
            for chunk in step["chunks"]
            if chunk.get("decision") in {"rrf_text_coverage", "rrf_consensus", "rrf_diagram_label", "dense_acronym_text"}
        ]
        decisions.append({
            "round": key[0], "taskIndex": key[1],
            "rerankTopCount": len(top) if top is not None else None,
            "rerankTopDiagrams": sum(chunk["chunkType"] == "DIAGRAM" for chunk in top) if top is not None else None,
            "retainedText": [chunk for chunk in retained if chunk["decision"] != "rrf_diagram_label"],
            "retainedDiagrams": [chunk for chunk in retained if chunk["decision"] == "rrf_diagram_label"],
        })
    return decisions


def summarize_case(directory, row):
    capture = read_capture(directory, row)
    steps = capture["steps"]

    def durations(name):
        return [step["durationMs"] for step in steps
                if step["name"] == name and isinstance(step.get("durationMs"), (int, float))]

    synthesis = durations("synthesis")
    qc = durations("evaluator")
    retries = [step.get("retry_reason") for step in steps if step.get("retry_reason")]
    return {
        "caseId": row["caseId"],
        "judgePassed": row.get("requiredPointsPass"),
        "citationPassed": row.get("citationPass"),
        "outcome": row.get("outcome"),
        "sourceChunkIds": [source.get("chunkId") for source in capture.get("sources", [])],
        "totalMs": row.get("latencyMs"),
        "attempts": capture["synthesisAttempts"],
        "retrievalMs": durations("retrieval"),
        "followUpPlanningMs": durations("plan_follow_up"),
        "readGroupMs": durations("read_group"),
        "synthesisMsByAttempt": synthesis,
        "qcMsByCall": qc,
        "retryReasons": retries,
        "retrievalRounds": [
            {key: step.get(key) for key in ("round", "durationMs", "stop_reason")}
            for step in steps if step["name"] == "evidence_round"
        ],
        "attemptDetails": [
            {key: step.get(key) for key in ("name", "attempt", "durationMs", "outcome", "retry_reason")}
            for step in steps if step["name"] in ("synthesis", "evaluator")
        ],
        "contextDecisions": context_decisions(steps, capture.get("sources", [])),
        "citationPages": [
            {"documentId": citation["documentId"], "pageNumber": citation["pageNumber"]}
            for citation in row.get("citations") or []
        ],
    }


def read_cases(directory):
    with (directory / "samples.jsonl").open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def compare_runs(directories, case_id):
    baseline_report = None
    cases = {}
    counters = {}
    for directory in directories:
        run = directory.name
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        rows = read_cases(directory)
        if baseline_report is None:
            baseline_report = report
            baseline_ids = {row["caseId"] for row in rows}
        else:
            for field in ("datasetHash", "corpusHash", "split", "observedConfiguration", "judgeModel", "documents"):
                if report.get(field) != baseline_report.get(field):
                    raise ValueError(f"{run}: {field} differs from {directories[0].name}")
            if {row["caseId"] for row in rows} != baseline_ids:
                raise ValueError(f"{run}: cases differ from {directories[0].name}")
        counters[run] = dict(cases=0, passed=0, qcCases=0, firstQcAccepted=0, retries=0)
        for row in rows:
            if case_id and row["caseId"] != case_id:
                continue
            summary = summarize_case(directory, row)
            attempts = summary["attempts"]
            qc = [step for step in summary["attemptDetails"] if step["name"] == "evaluator"]
            first_accepted = bool(qc and qc[0]["attempt"] == 1 and qc[0]["outcome"] == "accepted")
            expected_answer = row["expected"]["behavior"] == "answer"
            passed = summary["judgePassed"] is True and (
                summary["citationPassed"] is True if expected_answer else
                row.get("answerFound") is False and not row.get("citations")
            )
            if expected_answer:
                passed = passed and row.get("answerFound") is True
            totals = counters[run]
            totals["cases"] += 1
            totals["passed"] += passed
            totals["qcCases"] += bool(qc)
            totals["firstQcAccepted"] += first_accepted
            totals["retries"] += max(0, attempts - 1)
            comparisons = cases.setdefault(row["caseId"], [])
            current_ids = summary["sourceChunkIds"]
            baseline_ids_for_case = comparisons[0]["sourceChunkIds"] if comparisons else current_ids
            comparable_sources = current_ids and all(current_ids) and baseline_ids_for_case and all(baseline_ids_for_case)
            comparisons.append(dict(summary, run=run, passed=passed, firstQcAccepted=first_accepted if qc else None,
                                    contextChanged=current_ids != baseline_ids_for_case if comparable_sources else None))
    if case_id and not cases:
        raise ValueError(f"case not found: {case_id}")
    for case, comparisons in cases.items():
        times = [row["totalMs"] for row in comparisons if isinstance(row["totalMs"], (int, float))]
        print(json.dumps(dict(caseId=case, medianMs=median(times) if times else None, runs=comparisons),
                         ensure_ascii=False))
    print(json.dumps(dict(baseline=directories[0].name, runTotals=counters), ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+", metavar="directory")
    parser.add_argument("--case", help="Only report the selected benchmark case ID")
    args = parser.parse_args()
    if len(args.directories) > 1:
        try:
            compare_runs(args.directories, args.case)
        except ValueError as error:
            parser.error(str(error))
        return
    directory, = args.directories
    rows = read_cases(directory)
    selected = [row for row in rows if args.case is None or row["caseId"] == args.case]
    if args.case and not selected:
        parser.error(f"case not found: {args.case}")
    for row in selected:
        print(json.dumps(summarize_case(directory, row), ensure_ascii=False))


if __name__ == "__main__":
    main()
