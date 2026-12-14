"""Repeat Ragas on frozen dev inputs without modifying benchmark reports."""
import argparse
import asyncio
from datetime import datetime
from importlib.metadata import version
import json
import os
from pathlib import Path
from statistics import mean

from run_benchmark import ragas_contexts, read_capture, write_json

ROOT = Path(__file__).resolve().parent / "results"
CASES = ("dev-diagram-rdt22", "tech-material-01", "dev-material-compare",
         "dev-calc-cloth", "dev-follow-size")


def snapshots(directory):
    rows = {row["caseId"]: row for row in map(json.loads,
            (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines())}
    inputs = {}
    for case in CASES:
        row = rows[case]
        capture = read_capture(directory, row)
        original = ragas_contexts(capture, include_positions=False)
        updated = ragas_contexts(capture)
        if not original or not row["answerFound"] or not row["referenceAnswer"]:
            raise ValueError(f"Incomplete input: {case}")
        variants = {"original": original}
        if updated != original:
            variants["position"] = updated
        for label, contexts in variants.items():
            inputs[f"{case}/{label}"] = dict(user_input=row["question"],
                response=row["answer"], reference=row["referenceAnswer"],
                retrieved_contexts=contexts)
    return inputs


def diagnostic_inputs(directory):
    frozen = snapshots(directory)
    rows = {r["caseId"]: r for r in map(json.loads,
            (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines())}
    pairs = {}
    for case in CASES:
        if case == "dev-follow-size":
            continue
        baseline = frozen[case + "/original"]
        contexts = baseline["retrieved_contexts"]
        sources = [s for s in read_capture(directory, rows[case])["sources"]
                   if isinstance(s.get("text"), str) and s["text"].strip()]
        if [s["text"] for s in sources] != contexts:
            raise ValueError(f"Source mismatch: {case}")
        if case == "dev-diagram-rdt22":
            label = "withoutLossSource"
            changed = [s["text"] for s in sources if not (
                s["sourceId"] == "S3" and s["pageNumber"] == 5
                and "mất gói" in s["text"].lower())]
            if len(changed) != len(contexts) - 1:
                raise ValueError("Expected one loss diagram on page 5")
        elif case == "dev-calc-cloth":
            # This variant tests question-derived constraints only. It is not evidence.
            label = "withQuestion"
            changed = [f"[Câu hỏi người dùng, không phải tài liệu]\n{baseline['user_input']}", *contexts]
        else:
            label = "sourceHeaders"
            changed = []
            for s in sources:
                header = f"Tài liệu {s['documentId']} | Trang {s['pageNumber']}"
                if s["chunkType"] == "TABLE":
                    columns = next(line for line in s["text"].splitlines() if line.startswith("|"))
                    header += f" | Cột bảng: {columns}"
                changed.append(f"[{header}]\n{s['text']}")
        pairs[case + "/original"] = baseline
        pairs[case + "/" + label] = dict(baseline, retrieved_contexts=changed)
    return pairs


def compare(summary):
    comparisons = {}
    for key, variant in summary.items():
        case, label, metric = key.split("/")
        if label == "original":
            continue
        original = summary[f"{case}/original/{metric}"]
        errors = original["errors"] + variant["errors"]
        comparisons[key] = dict(original=original["mean"], variant=variant["mean"],
                                errors=errors, delta=None if errors else variant["mean"] - original["mean"])
    return comparisons


class Recorder:
    """Keep structured statement and classification responses, without prompts or credentials."""
    def __init__(self, llm):
        self.generate = llm.agenerate
        llm.agenerate = self.agenerate
        self.details = []

    async def agenerate(self, *args, **kwargs):
        result = await self.generate(*args, **kwargs)
        self.details.append(result.model_dump(mode="json"))
        return result


async def replay(inputs, output, metrics, recorder, repeats):
    groups = {}
    errors = 0
    with (output / "scores.jsonl").open("x", encoding="utf-8") as stream:
        for trial in range(1, repeats + 1):
            for key, data in inputs.items():
                for name, (metric, field) in metrics.items():
                    recorder.details.clear()
                    entry = dict(input=key, trial=trial, metric=name, details=recorder.details)
                    scores = groups.setdefault(f"{key}/{name}", [])
                    try:
                        result = await metric.ascore(user_input=data["user_input"],
                            retrieved_contexts=data["retrieved_contexts"], **{field: data[field]})
                        score = float(result.value)
                        if not 0 <= score <= 1:
                            raise ValueError("Invalid score")
                        entry["score"] = score
                        scores.append(score)
                    except Exception as exc:
                        entry["error"] = type(exc).__name__
                        errors += 1
                    print(json.dumps(entry, ensure_ascii=False), file=stream, flush=True)
                    print(trial, key, name, entry.get("score", entry.get("error")), flush=True)
    summary = {key: dict(scored=len(values), errors=repeats-len(values),
                         mean=mean(values) if values else None, scores=values)
               for key, values in groups.items()}
    write_json(output / "summary.json", summary)
    return errors


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--diagnose", action="store_true",
                        help="Compare paired Faithfulness inputs for diagnosis only")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Expected positive repeats")
    directory = ROOT / "0010"
    report = json.loads((directory / "ragas_report.json").read_text(encoding="utf-8"))
    inputs = diagnostic_inputs(directory) if args.diagnose else snapshots(directory)
    if not args.dry_run and not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY or use --dry-run")
    prefix = "diagnostic-0010-" if args.diagnose else "ragas-0010-"
    output = ROOT / "replays" / datetime.now().strftime(prefix + "%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    print(output, flush=True)
    write_json(output / "inputs.json", inputs)
    write_json(output / "config.json", dict(model=report["judgeModel"], repeats=args.repeats,
               version=version("ragas"), dryRun=args.dry_run, diagnostic=args.diagnose))
    if args.dry_run:
        return 0
    if version("ragas") != report["ragasVersion"]:
        parser.error("Use the same Ragas version as 0010")
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import Faithfulness, ContextRecall
    async with AsyncOpenAI(timeout=60, max_retries=2) as client:
        llm = llm_factory(report["judgeModel"], client=client)
        recorder = Recorder(llm)
        metrics = {"faithfulness": (Faithfulness(llm=llm), "response"),
                   "contextRecall": (ContextRecall(llm=llm), "reference")}
        if args.diagnose:
            del metrics["contextRecall"]
        errors = await replay(inputs, output, metrics, recorder, args.repeats)
        if args.diagnose:
            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            comparisons = compare(summary)
            write_json(output / "comparison.json", comparisons)
            print(json.dumps(comparisons, indent=2))
        return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
