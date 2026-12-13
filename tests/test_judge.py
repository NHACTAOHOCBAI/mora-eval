import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from test_ragas import benchmark


def sample():
    return {"httpStatus": 200, "answerFound": True, "answer": "Answer",
            "question": "Question", "referenceAnswer": "Reference",
            "expected": {"required_points": ["First", "Second"]}, "citationPass": True}


def completion(points):
    return 200, {"choices": [{"finish_reason": "stop",
                              "message": {"content": json.dumps({"points": points})}}]}


class JudgeTest(unittest.TestCase):
    def test_cleanup_only_removes_verified_staging_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "results" / "0001"
            staging = root / "captures"
            staging.mkdir()
            (directory / "captures").mkdir(parents=True)
            request = "12345678-1234-1234-1234-123456789abc"
            row = dict(requestId=request, spaceId=14, traceStatus="matched",
                       captureFile="captures/case.json")
            source = staging / f"{request}.json"
            saved = directory / row["captureFile"]
            data = json.dumps(dict(requestId=request, spaceId=14))
            source.write_text(data)
            with patch.object(benchmark, "ROOT", root):
                for content, change in [
                    ("{}", {}), (data + " ", {}), (data, {"spaceId": 15}),
                    (data, {"traceStatus": "phoenix_trace_missing"}),
                ]:
                    saved.write_text(content)
                    benchmark.cleanup_captures(directory, staging, [dict(row, **change)])
                    self.assertTrue(source.exists())
                benchmark.cleanup_captures(directory, staging, [row])
                self.assertFalse(source.exists())
                self.assertEqual(saved.read_text(), data)

    def test_run_numbers_follow_highest_existing_number(self):
        with tempfile.TemporaryDirectory() as temp:
            results = Path(temp)
            (results / ("a" * 32)).mkdir()
            (results / "prepared.json").touch()
            self.assertEqual(benchmark.create_run_directory(results).name, "0001")
            (results / "0009").mkdir()
            self.assertEqual(benchmark.create_run_directory(results).name, "0010")
            self.assertEqual(benchmark.create_run_directory(results).name, "0011")

    def test_run_automatically_grades_and_saves_cases(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(benchmark, "ROOT", Path(temp)),
            patch.object(benchmark, "judge_key", return_value="test"),
            patch.object(benchmark, "load_prepared", return_value={"spaceId": 14}),
            patch.object(benchmark, "wait_ready"),
            patch.object(benchmark, "ask_case", side_effect=lambda *args: dict(
                sample(), requestId=args[2]["id"], latencyMs=1)),
            patch.object(benchmark, "attach_trace", side_effect=lambda row, *args: row.update(traceStatus="matched")),
            patch.object(benchmark, "http", return_value=completion([
                {"pass": True, "reason": "Present"}, {"pass": True, "reason": "Present"},
            ])) as request,
        ):
            args = SimpleNamespace(phoenix="http://localhost:6006", captures=Path(temp),
                                   chat_timeout=1, trace_timeout=1, judge_model="test")
            cases = [{"id": str(index)} for index in range(5)]
            self.assertEqual(benchmark.run(MagicMock(), {}, cases, args), 0)
            self.assertEqual(request.call_count, 5)
            report_path, = Path(temp).glob("results/*/report.json")
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["runId"], "0001")
            self.assertTrue(report["smokePassed"])
            self.assertEqual(report["correctAnswerAndCitationCases"], 5)
            self.assertFalse(report["manualReviewComplete"])

    def test_no_answer_is_failed_without_calling_judge(self):
        row = dict(sample(), answerFound=False)
        with patch.object(benchmark, "http") as request:
            benchmark.judge_case(row, "test", "key")
        request.assert_not_called()
        self.assertIs(row["requiredPointsPass"], False)
        self.assertEqual([grade["pass"] for grade in row["judge"]["points"]], [False, False])

    def test_invalid_judge_result_leaves_grade_unknown(self):
        row = dict(sample(), requiredPointsPass=True)
        with patch.object(benchmark, "http", return_value=completion([])):
            benchmark.judge_case(row, "test", "key")
        self.assertIsNone(row["requiredPointsPass"])
        report = benchmark.report("run", [row])
        self.assertEqual(report["judgeErrors"], 1)
        self.assertIsNone(report["correctAnswerAndCitationCases"])
