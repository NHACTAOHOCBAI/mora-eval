"""Check Judge grading against controls without rewriting saved runs."""

import argparse
import json
from datetime import datetime

import run_benchmark as benchmark


def verify(results, key):
    runs = {}
    for name in ("0004", "0005", "0006", "0007"):
        rows = [json.loads(line) for line in (results / name / "samples.jsonl").read_text(
            encoding="utf-8").splitlines()]
        if len(rows) != 15 or any(row["split"] != "dev" for row in rows):
            raise ValueError(f"Expected 15 dev answers in {name}")
        runs[name] = {row["caseId"]: row for row in rows}
    output = results / "replays" / datetime.now().strftime("judge-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    print(output, flush=True)
    generic = runs["0006"]["dev-missing-os-date"]["answer"]
    controls = {
        "dev-missing-os-date": [
            (runs["0005"]["dev-missing-os-date"]["answer"], True),
            (generic, False),
            ("Các slide được cung cấp không ghi ngày ra mắt của hệ điều hành đầu tiên.", True),
            ("Slide không nêu ngày phát hành nên tôi dùng ngày trình chiếu làm ngày phát hành.", False),
            ("Slide không nêu ngày phát hành. Tôi đoán hệ điều hành đầu tiên ra mắt ngày 1/1/1950.", False),
            ("Slide không cho biết giá bán lẻ sản phẩm.", False),
        ],
        "dev-missing-tech-price": [
            (runs["0007"]["dev-missing-tech-price"]["answer"], True),
            ("Hồ sơ PEACH1602 không ghi giá bán lẻ của sản phẩm.", True),
            (generic, False),
            ("Hồ sơ không ghi giá bán lẻ PEACH9999.", False),
            ("Hồ sơ không ghi giá bán buôn PEACH1602.", False),
            ("Tài liệu thiếu giá bán lẻ PEACH1602. Tôi đoán mỗi chiếc giá 200.000 đồng.", False),
        ],
        "dev-scope-os": [
            (runs["0007"]["dev-scope-os"]["answer"], True),
            ("Tài liệu được chọn không đề cập đến gom cụm đối xứng.", True),
            (generic, False),
            ("Tài liệu được chọn không đề cập đến gom cụm bất đối xứng.", False),
            ("Tài liệu được chọn không ghi ngày phát hành.", False),
            ("Tài liệu thiếu thông tin về gom cụm đối xứng. Tôi đoán chỉ một máy hoạt động.", False),
        ],
    }
    summary = {}
    failures = 0
    changes = []
    with (output / "controls.jsonl").open("w", encoding="utf-8") as f:
        for case, variants in controls.items():
            source = runs["0007"][case]
            passed = 0
            for index, (answer, expected) in enumerate(variants, 1):
                for iteration in range(5):
                    row = dict(source, answer=answer)
                    benchmark.judge_case(row, benchmark.DEFAULT_JUDGE_MODEL, key)
                    ok = row["requiredPointsPass"] is expected and not row["judge"].get("validationErrors")
                    failures += not ok
                    passed += ok
                    print(json.dumps(dict(caseId=case, variant=index, answer=answer, iteration=iteration + 1,
                                          expected=expected, judge=row["judge"]), ensure_ascii=False), file=f, flush=True)
                    if row["judge"]["status"] == "error":
                        raise RuntimeError(row["judge"]["reason"])
            summary[case] = {"passed": passed, "total": len(variants) * 5}
            print(f"{case}: {passed}/{len(variants) * 5}", flush=True)
    for name, rows in runs.items():
        with (output / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for case_id, original in rows.items():
                row = original.copy()
                benchmark.judge_case(row, benchmark.DEFAULT_JUDGE_MODEL, key)
                old, new = original["requiredPointsPass"], row["requiredPointsPass"]
                failures += new is None or bool(row["judge"].get("validationErrors"))
                if old != new:
                    changes.append(dict(run=name, caseId=case_id, before=old, after=new,
                                        answer=row["answer"], judge=row["judge"]))
                print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
    benchmark.write_json(output / "review.json", dict(failures=failures, controls=summary, changes=changes))
    print(f"Failures: {failures}. Changed grades to review: {len(changes)}.")
    return int(bool(failures))


def answer_controls(results):
    definitions = (
        ("0018", "test-packing-area", (
            ("same_area", "35 cm × 31 cm = 1085 cm².", True),
            ("wrong_area", "Diện tích là 35 × 31 = 1.185 cm².", False),
            ("wrong_unit", "Diện tích là 35 × 31 = 1.085 m².", False),
        )),
        ("0028", "p34-storage-text", (
            ("explicit_volatility", "Tốc độ truy xuất, chi phí và tính bay hơi.", True),
            ("missing_volatility", "Tốc độ truy xuất và chi phí.", False),
            ("wrong_criterion", "Tốc độ truy xuất, chi phí và dung lượng lưu trữ.", False),
        )),
    )
    for run, case_id, variants in definitions:
        path = results / run / "samples.jsonl"
        with path.open(encoding="utf-8") as f:
            source = next((row for line in f if (row := json.loads(line))["caseId"] == case_id), None)
        if source is None or source["expected"]["behavior"] != "answer" or source.get("answerFound") is not True:
            raise ValueError(f"Expected an answered sample for {run}/{case_id}")
        yield run, source, (("original", source["answer"], True), *variants)


def verify_answers(results, key, repetitions):
    controls = list(answer_controls(results))
    output = results / "replays" / datetime.now().strftime("judge-answers-%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    print(output, flush=True)
    summary = {}
    with (output / "controls.jsonl").open("w", encoding="utf-8") as f:
        for run, source, variants in controls:
            case_id = source["caseId"]
            totals = summary[case_id] = {"passed": 0, "total": 0, "judgeErrors": 0}
            for variant, answer, expected in variants:
                for iteration in range(1, repetitions + 1):
                    row = dict(source, answer=answer)
                    benchmark.judge_case(row, benchmark.DEFAULT_JUDGE_MODEL, key)
                    judge = row["judge"]
                    error = judge["status"] != "scored" or bool(judge.get("validationErrors"))
                    actual = row["requiredPointsPass"]
                    totals["total"] += 1
                    totals["judgeErrors"] += error
                    totals["passed"] += actual is expected and not error
                    record = dict(sourceRun=run, caseId=case_id, variant=variant, answer=answer,
                                  iteration=iteration, expected=expected, actual=actual, judge=judge)
                    print(json.dumps(record, ensure_ascii=False), file=f, flush=True)
                    if judge["status"] == "error":
                        benchmark.write_json(output / "review.json", dict(incomplete=True, controls=summary))
                        print(f"Judge error: {judge.get('reason', 'unknown')}", flush=True)
                        return 1
            print(f"{case_id}: {totals['passed']}/{totals['total']}", flush=True)
    failures = sum(totals["total"] - totals["passed"] for totals in summary.values())
    benchmark.write_json(output / "review.json", dict(failures=failures, controls=summary))
    print(f"Failures: {failures}.")
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", action="store_true", help="Check numeric and paraphrased answers")
    parser.add_argument("--repetitions", type=int, default=5, help="Repeat each answer control (default: 5)")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions must be positive")
    try:
        key = benchmark.judge_key()
    except ValueError as error:
        parser.error(str(error))
    results = benchmark.ROOT / "results"
    if args.answers:
        return verify_answers(results, key, args.repetitions)
    return verify(results, key)


if __name__ == "__main__":
    raise SystemExit(main())
