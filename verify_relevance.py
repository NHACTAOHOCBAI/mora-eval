"""Paired ACK0 and Answer Relevancy diagnostics on saved dev run 0010."""
import argparse
import asyncio
from datetime import datetime
from importlib.metadata import version
import json
import os
from statistics import mean

from verify_ragas import ROOT, read_capture, ragas_contexts, write_json
from relevance_metrics import EMBEDDING, RelevanceMetrics



def prepare(directory):
    def rows(name):
        return map(json.loads, (directory / name).read_text(encoding="utf-8").splitlines())

    grades = {g["requestId"]: g for g in rows("ragas_samples.jsonl")}
    cases = {}
    for row in rows("samples.jsonl"):
        grade = grades[row["requestId"]]
        if row["caseId"] != grade["caseId"] or row["split"] != "dev":
            raise ValueError("Sample mismatch")
        if row["expected"]["behavior"] == "insufficient_evidence":
            continue
        cases[row["caseId"]] = dict(question=row["question"], response=row["answer"],
            judge=row["requiredPointsPass"], saved=grade["metrics"]["answerRelevancy"]["score"])
        if row["caseId"] == "dev-diagram-rdt22":
            capture = read_capture(directory, row)
    if len(cases) != 12 or "dev-diagram-rdt22" not in cases:
        raise ValueError("Expected 12 answered dev cases")
    sources = {s["sourceId"]: s for s in capture["sources"]}
    for key, side in (("S6", "trái"), ("S7", "phải")):
        if sources[key].get("diagramPosition") != side or sources[key]["pageNumber"] != 2:
            raise ValueError("Unexpected diagram layout")
    contexts = {"right": ragas_contexts({"sources": [sources["S7"]]}),
                "both": ragas_contexts({"sources": [sources["S6"], sources["S7"]]}),
                "full": ragas_contexts(capture)}
    statements = {"original": "Bên nhận gửi ack0 khi nhận pkt1 bị lỗi.",
                  "explicit": "Trong hình rdt2.2 bên phải, bên nhận gửi ack0 khi nhận pkt1 bị lỗi."}
    return dict(cases=cases, contexts=contexts, statements=statements)


def prepare_coverage(directory):
    rows = (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines()
    row, = [r for r in map(json.loads, rows) if r["caseId"] == "dev-material-compare"]
    warning = "\n\nMình chỉ tổng hợp được phần có căn cứ trong phạm vi đã đọc."
    answer = row["answer"]
    if row["outcome"] != "partial_coverage" or not answer.endswith(warning):
        raise ValueError("Expected the saved partial coverage warning")
    # Only the terminal warning changes. Do not regenerate or correct the answer.
    return dict(coverage=True, contexts={}, statements={}, cases={
        label: dict(question=row["question"], response=text, saved=None)
        for trial in range(1, 4)
        for label, text in ((f"original-{trial}", answer),
                            (f"withoutWarning-{trial}", answer.removesuffix(warning)))
    })


async def measure(data, output, client, model, repeats):
    from ragas.embeddings.base import embedding_factory
    from ragas.llms import llm_factory
    from ragas.metrics.collections import Faithfulness

    llm = llm_factory(model, client=client)
    embedding = embedding_factory("openai", model=EMBEDDING, client=client)
    faith = Faithfulness(llm=llm)
    metrics = RelevanceMetrics(llm, embedding)
    results = {}
    with (output / "scores.jsonl").open("x", encoding="utf-8") as stream:
        async def record(key, task):
            item = {"key": key}
            try:
                item.update(await task)
            except Exception as exc:
                item["error"] = type(exc).__name__
            results[key] = item
            print(json.dumps(item, ensure_ascii=False), file=stream, flush=True)
            print(key, item.get("score", item.get("error")), flush=True)

        async def verdict(statement, contexts):
            # Freeze the claim to isolate the NLI step in Ragas 0.4.4.
            result = await faith._create_verdicts([statement], "\n".join(contexts))
            if len(result.statements) != 1:
                raise ValueError("Expected one verdict")
            phrase = result.statements[0]
            return dict(score=float(phrase.verdict), detail=phrase.model_dump(mode="json"))

        for trial in range(repeats):
            for scope, contexts in data["contexts"].items():
                for label, statement in data["statements"].items():
                    await record(f"ack/{scope}/{label}/{trial+1}", verdict(statement, contexts))
        for case_id, case in data["cases"].items():
            for label, name in (("default", "answerRelevancy"), ("vi", "answerRelevancyVi")):
                await record(f"{case_id}/{label}", metrics.score(name, case["question"], case["response"]))
    return summarize(data, results)


def summarize(data, results):
    def average(values):
        return mean(values) if values else None

    ack, pairs = {}, {}
    for key, item in results.items():
        if key.startswith("ack/"):
            ack.setdefault(key.rsplit("/", 1)[0], []).append(item.get("score"))
    for case_id, case in data["cases"].items():
        base, vi = (results[f"{case_id}/{label}"].get("score") for label in ("default", "vi"))
        pairs[case_id] = dict(saved=case["saved"], default=base, vi=vi,
                              delta=vi-base if None not in (vi, base) else None)
    valid = [p for p in pairs.values() if p["delta"] is not None]
    if data.get("coverage"):
        comparison = {}
        for metric in ("default", "vi"):
            original = [pairs[f"original-{i}"][metric] for i in range(1, 4)]
            variant = [pairs[f"withoutWarning-{i}"][metric] for i in range(1, 4)]
            comparison[metric] = dict(original=original, withoutWarning=variant,
                delta=None if None in original + variant else mean(variant) - mean(original))
        return dict(errors=sum("error" in v for v in results.values()), comparison=comparison)
    return dict(errors=sum("error" in v for v in results.values()), ack=ack, paired=len(valid),
                means={k: average([p[k] for p in valid]) for k in ("saved", "default", "vi", "delta")},
                cases=pairs)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--coverage", action="store_true", help="Replay the warning from dev 0012 in three pairs")
    parser.add_argument("--ack-repeats", type=int, default=3)
    args = parser.parse_args()
    if args.ack_repeats < 1:
        parser.error("Expected positive repeats")
    directory = ROOT / ("0012" if args.coverage else "0010")
    report = json.loads((directory / "ragas_report.json").read_text(encoding="utf-8"))
    if version("ragas") != report["ragasVersion"] or version("ragas") != "0.4.4":
        parser.error("Use Ragas 0.4.4 for the frozen NLI test")
    data = prepare_coverage(directory) if args.coverage else prepare(directory)
    if not args.dry_run and not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY or use --dry-run")
    prefix = "coverage-0012-" if args.coverage else "relevance-0010-"
    output = ROOT / "replays" / datetime.now().strftime(prefix + "%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    print(output, flush=True)
    write_json(output / "inputs.json", data)
    write_json(output / "config.json", dict(model=report["judgeModel"], embedding=EMBEDDING,
        ragas=version("ragas"), ackRepeats=0 if args.coverage else args.ack_repeats, dryRun=args.dry_run))
    if args.dry_run:
        return 0
    from openai import AsyncOpenAI
    async with AsyncOpenAI(timeout=60, max_retries=2) as client:
        summary = await measure(data, output, client, report["judgeModel"], args.ack_repeats)
    write_json(output / "summary.json", summary)
    print(json.dumps(summary, indent=2))
    return int(bool(summary["errors"]))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
