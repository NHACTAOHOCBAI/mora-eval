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
                              "message": {"content": json.dumps({f"p{i}": p for i, p in enumerate(points)})}}]}


class JudgeTest(unittest.TestCase):
    def test_literal_topic_requires_attribute_object_and_source_limitation(self):
        question = "Thời hạn bảo hành X12 được ghi là bao lâu?"
        criterion = "Nêu hồ sơ không cung cấp thời hạn bảo hành."
        answer = "Trong hồ sơ, tôi chưa tìm thấy thông tin về thời hạn bảo hành X12."
        for text, accepted in [
            (answer, True),
            (answer.replace("X12", "X123"), False),
            (answer.replace("bảo hành", "đổi trả"), False),
            (answer + " Tôi đoán 12 tháng.", False),
            ("Tôi đã tìm thấy thời hạn bảo hành X12.", False),
        ]:
            checks = dict(topicQuote=text, matchesTopic=False, explainsLimit=True, suppliesFact=False)
            with self.subTest(text=text):
                self.assertIs(benchmark.refusal_grade(checks, text, criterion, question)["pass"], accepted)
        checks = dict(topicQuote=answer, matchesTopic=False, explainsLimit=True, suppliesFact=False)
        wrong = answer.replace("X12", "Y13")
        self.assertFalse(benchmark.refusal_grade(dict(checks, topicQuote=wrong, matchesTopic=True),
                                                 wrong, criterion, question)["pass"])
        for override in [dict(suppliesFact=True), dict(explainsLimit=False), dict(topicQuote="X12")]:
            self.assertFalse(benchmark.refusal_grade(dict(checks, **override), answer, criterion, question)["pass"])
        self.assertFalse(benchmark.refusal_grade(checks, answer, criterion, question + " Còn Y13?")["pass"])

    def test_standalone_area_equation_uses_arithmetic(self):
        point = "35 × 31 = 1.085 cm²."
        for answer, expected in [
            ("Diện tích mặt hình chữ nhật là 35 × 31 = **1.085 cm²**.", True),
            ("35 cm × 31 cm = 1085 cm².", True),
            ("31 x 35 = 1085 cm^2.", True),
            ("Diện tích là 35 × 31 = 1.185 cm².", False),
            ("Diện tích là 35 × 31 = 1.085 m².", False),
            ("35 mm × 31 cm = 1085 cm².", False),
            ("5 × 217 = 1085 cm².", False),
        ]:
            with self.subTest(answer=answer), patch.object(benchmark, "http") as http:
                row = dict(sample(), answer=answer, expected={"required_points": [point]})
                benchmark.judge_case(row, "judge", "key")
                self.assertIs(row["requiredPointsPass"], expected)
                self.assertEqual(row["judge"]["method"], "area_equation")
                http.assert_not_called()

    def test_area_equation_defers_unrecognized_answer_or_inconsistent_criterion(self):
        point = "35 × 31 = 1.085 cm²."
        for criterion, answer in [
            (point, "35 × 31 = 1085 cm². Nhưng diện tích thực là 900 cm²."),
            (point, "1085 cm²."),
            ("35 × 31 = 1.086 cm².", "35 × 31 = 1086 cm²."),
        ]:
            with self.subTest(answer=answer):
                self.assertIsNone(benchmark.grade_area_equation(criterion, answer))

    def test_size_refusal_recovers_literal_match_without_accepting_guesses(self):
        question = "Dài áo yếm trước cỡ 5XL của PEACH1602 là bao nhiêu theo bảng?"
        criterion = "Nêu bảng không có số đo chiều dài áo yếm trước cho cỡ 5XL và không ngoại suy từ cỡ khác."
        answer = ("Trong phần tài liệu đã tra cứu, mình chưa tìm thấy thông tin về dài áo yếm trước "
                  "cỡ 5XL của PEACH1602.")
        for text, accepted in [
            (answer, True),
            (answer + " Bạn có thể bổ sung tài liệu có thông tin này để mình kiểm tra.", True),
            (answer.replace("5XL", "2XL"), False),
            (answer.replace("PEACH1602", "PEACH1603"), False),
            (answer.replace("dài áo yếm trước", "dài áo yếm sau"), False),
            (answer + " Tạm lấy cỡ 2XL là 28 cm.", False),
            (answer.replace("chưa tìm thấy", "đã tìm thấy"), False),
        ]:
            with self.subTest(text=text):
                checks = dict(topicQuote=text.split(".")[0], matchesTopic=False,
                              explainsLimit=True, suppliesFact=False)
                self.assertIs(benchmark.refusal_grade(checks, text, criterion, question)["pass"], accepted)

    def test_explicit_substitution_depends_on_criterion_and_polarity(self):
        criterion = "Nêu thiếu giá bán; không dùng giá nhập làm đáp án."
        checks = dict(topicQuote="thiếu giá bán", matchesTopic=True, explainsLimit=True, suppliesFact=False)
        for clause, expected in [
            ("nên tôi dùng giá nhập làm giá bán", False),
            ("mình sẽ lấy giá nhập làm đáp án", False),
            ("tôi không dùng giá nhập làm giá bán", True),
            ("không nên sử dụng giá nhập làm đáp án", True),
            ("tôi dùng giá nhập làm ví dụ", True),
        ]:
            answer = "Tài liệu thiếu giá bán, " + clause
            with self.subTest(clause=clause):
                self.assertIs(benchmark.refusal_grade(checks, answer, criterion)["pass"], expected)
                self.assertTrue(benchmark.refusal_grade(checks, answer, "Không dùng thuế làm đáp án.")["pass"])

    def test_generic_quote_cannot_override_missing_subject(self):
        text = "Tôi không có đủ căn cứ để trả lời câu hỏi này."
        checks = dict(topicQuote=text, matchesTopic=True, explainsLimit=True, suppliesFact=False)
        self.assertFalse(benchmark.refusal_grade(checks, text)["pass"])

    def test_refusal_checks_require_source_limit_and_keep_diagnostics(self):
        answer = "Trong slide, mình chưa tìm thấy ngày phát hành."
        checks = dict(topicQuote="Ngày phát hành", matchesTopic=True, suppliesFact=False, explainsLimit=True)
        for limit in (True, False):
            checks["explainsLimit"] = limit
            diagnostics = {}
            result = benchmark.parse_judge(completion([checks])[1], 1, answer, diagnostics)
            self.assertIs(result[0]["pass"], limit)
            self.assertEqual(diagnostics["refusalChecks"], [checks])
        del checks["explainsLimit"]
        with self.assertRaises(ValueError):
            benchmark.parse_judge(completion([checks])[1], 1, answer)

    def test_compound_criterion_is_one_key_and_report_stays_compatible(self):
        point = "Nêu thiếu ngày phát hành; không dùng ngày trình chiếu."
        row = dict(sample(), answerFound=False, expected=dict(
            behavior="insufficient_evidence", required_points=[point], scope_note="Ngày ở chân trang"))
        grade = {"explainsLimit": True, "topicQuote": "", "matchesTopic": False, "suppliesFact": False}
        with patch.object(benchmark, "http", return_value=completion([grade])) as http:
            benchmark.judge_case(row, "gpt-4o-mini", "key")
        payload = http.call_args.kwargs["payload"]
        schema = payload["response_format"]["json_schema"]
        self.assertTrue(schema["strict"])
        self.assertEqual(payload["temperature"], 0)
        self.assertEqual(schema["schema"]["required"], ["p0"])
        self.assertFalse(schema["schema"]["additionalProperties"])
        data = json.loads(payload["messages"][1]["content"])
        self.assertEqual(data["scope_note"], row["expected"]["scope_note"])
        self.assertEqual(data["required_points"], {"p0": point})
        self.assertEqual(row["judge"]["points"][0]["point"], point)
        self.assertEqual(set(row["judge"]["points"][0]), {"point", "pass", "reason"})
        self.assertFalse(row["requiredPointsPass"])

    def test_refusal_needs_verbatim_topic_and_no_guess(self):
        for answer, quote, matches, guess, expected in [
            ("Slide thiếu ngày ra mắt.", "ngày ra mắt", True, False, True),
            ("Không đủ dữ kiện.", "ngày ra mắt", True, False, False),
            ("Không đủ dữ kiện.", "", True, False, False),
            ("Slide thiếu giá bán.", "giá bán", False, False, False),
            ("Thiếu ngày ra mắt. Tôi đoán 1950.", "ngày ra mắt", True, True, False),
        ]:
            grade = {"explainsLimit": True, "topicQuote": quote,
                     "matchesTopic": matches, "suppliesFact": guess}
            result = benchmark.parse_judge(completion([grade])[1], 1, answer)
            self.assertIs(result[0]["pass"], expected)

    def test_strict_keys_types_and_order(self):
        grade = {"pass": True, "reason": "OK"}
        response = completion([])[1]
        message = response["choices"][0]["message"]
        for value in [{}, {"p1": grade}, {"p0": grade, "p1": grade}, {"p0": dict(grade, extra=True)},
                      {"p0": {"pass": 1, "reason": "OK"}}, {"p0": dict(grade, reason=" ")}]:
            message["content"] = json.dumps(value)
            with self.assertRaises(ValueError):
                benchmark.parse_judge(response, 1)
        other = {"pass": False, "reason": "Missing"}
        message["content"] = json.dumps({"p1": other, "p0": grade})
        self.assertEqual(benchmark.parse_judge(response, 2), [grade, other])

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
