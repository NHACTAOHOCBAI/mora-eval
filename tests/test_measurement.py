import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from test_judge import completion, sample
from test_ragas import benchmark as b


class MeasurementTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(sample(), answerFound=False, outcome="insufficient_evidence")
        self.row["expected"]["evidence"] = [
            {"document": "a", "pages": [1, 2]}, {"document": "b", "pages": [2]}]

    def analyze(self, pages, reason="insufficient_context", steps=()):
        capture = {"sources": [{"documentId": d, "pageNumber": p} for d, p in pages],
                   "steps": [*steps, {"name": "finalize", "reason": reason}]}
        b.analyze_case(self.row, {"a": 1, "b": 2}, capture)
        return self.row["failureStage"]

    def test_page_groups_and_unknown(self):
        self.assertEqual(self.analyze([(1, 2)]), "retrieval")
        self.assertEqual(self.row["missingEvidenceGroups"][0]["document"], "b")
        self.assertEqual(self.analyze([(1, 2), (2, 2)]), "generation")
        self.assertTrue(self.row["pageHit"])
        b.analyze_case(self.row, {}, None)
        self.assertIsNone(self.row["pageHit"])
        self.assertEqual(self.row["failureStage"], "unknown")
        self.assertIsNone(b.rates([self.row])["pageHitRate"])
        self.row["httpStatus"] = 500
        self.assertEqual(b.rates([self.row])["falseRefusalCases"], 0)

    def test_last_attempt_only(self):
        steps = [{"name": "citation_validation", "outcome": "rejected"}]
        self.assertEqual(self.analyze([], "qc_rejected", steps), "citation_validation")
        steps.append({"name": "evaluator", "outcome": "rejected"})
        self.assertEqual(self.analyze([], "qc_rejected", steps), "qc")
        self.row.update(answerFound=True, outcome="answered")
        self.assertIsNone(self.analyze([], None, steps))

    def test_clarification_and_reranking(self):
        self.row["outcome"] = "clarification"
        self.assertEqual(self.analyze([], steps=[dict(name="retrieval", reason="subject_clarification")]), "routing")
        self.assertEqual(self.row["failureReason"], "subject_clarification")
        rates = b.rates([self.row, dict(self.row, outcome="answered", answerFound=True, answer="ok"),
                         dict(self.row, httpStatus=500)])
        self.assertEqual(rates["answerRate"], 1/3)
        self.assertEqual(rates["unnecessaryClarificationRate"], 1/3)
        self.assertEqual(rates["falseRefusalRate"], 0)
        self.assertEqual(rates["answerUnknownCases"], 1)
        self.row.update(answerFound=True, outcome="answered", answer="wrong")
        hit = dict(chunkId="x", rank=1, documentId=2, pageNumber=2)
        steps = [dict(name="rrf_merge", chunks=[hit], taskIndex=1),
                 dict(name="rerank", chunks=[dict(hit, rank=7)], limit=5, taskIndex=1),
                 dict(name="evaluator", outcome="accepted")]
        self.assertEqual(self.analyze([(1, 1)], steps=steps), "reranking")
        self.assertTrue(self.row["qcAccepted"])
        steps[1]["taskIndex"] = 2
        self.assertEqual(self.analyze([(1, 1)], steps=steps), "retrieval")

    def test_numerical_and_completeness_failures(self):
        step = {"name": "numerical_validation", "outcome": "rejected"}
        self.assertEqual(self.analyze([], "qc_rejected", [step]), "numerical_validation")
        step = {"name": "evaluator", "outcome": "rejected", "reason": "incomplete_answer"}
        self.assertEqual(self.analyze([], "qc_rejected", [step]), "incomplete_answer")

    def test_format_retry(self):
        valid = completion([{"pass": True, "reason": "ok"}] * 2)
        invalid = completion([])
        invalid[1]["choices"][0]["message"]["content"] = "{"
        for bad in [invalid, completion([]), completion([{"pass": 1}] * 2)]:
            row = sample()
            with patch.object(b, "http", side_effect=[bad, valid]) as request:
                b.judge_case(row, "test", "test")
            self.assertTrue(row["requiredPointsPass"])
            self.assertEqual(request.call_count, 2)
        with patch.object(b, "http", return_value=completion([])) as request:
            b.judge_case(row, "test", "test")
        self.assertEqual(request.call_count, 2)
        self.assertIsNone(row["requiredPointsPass"])
        self.assertEqual(row["judge"]["reason"], "invalid_points_count")

    def test_no_retry_for_http_or_refusal(self):
        refusal = completion([])
        refusal[1]["choices"][0]["message"]["refusal"] = "refused"
        for result in [refusal, HTTPError("url", 401, "auth", {}, None)]:
            row = sample()
            with patch.object(b, "http", side_effect=[result]) as request:
                b.judge_case(row, "test", "test")
            self.assertEqual(request.call_count, 1)
            self.assertIsNone(row["requiredPointsPass"])
