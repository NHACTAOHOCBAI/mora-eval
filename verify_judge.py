"""Check refusal grading and regrade saved dev answers without touching original runs."""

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


if __name__ == "__main__":
    raise SystemExit(verify(benchmark.ROOT / "results", benchmark.judge_key()))
