"""Summarize latency and retry outcomes from a saved benchmark run."""

import argparse
import json
from pathlib import Path

from run_benchmark import read_capture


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
        "outcome": row.get("outcome"),
        "totalMs": row.get("latencyMs"),
        "attempts": capture["synthesisAttempts"],
        "retrievalMs": durations("retrieval"),
        "followUpPlanningMs": durations("plan_follow_up"),
        "readGroupMs": durations("read_group"),
        "synthesisMsByAttempt": synthesis,
        "qcMsByCall": qc,
        "retryReasons": retries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    rows = (directory / "samples.jsonl").read_text(encoding="utf-8").splitlines()
    for line in rows:
        print(json.dumps(summarize_case(directory, json.loads(line)), ensure_ascii=False))


if __name__ == "__main__":
    main()
