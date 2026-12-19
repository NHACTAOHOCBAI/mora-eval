import csv
import unittest
from collections import Counter
from unittest.mock import MagicMock, patch

from test_judge import completion
from test_ragas import benchmark


DATASET = benchmark.ROOT / "datasets/golden_generalization_v1.jsonl"


class DefenseBenchmarkTest(unittest.TestCase):
    def test_dataset_splits_and_review_sheet(self):
        _, rows = benchmark.load_inputs(DATASET)
        self.assertEqual(len(rows), 16)
        self.assertTrue(all(row["split"] == "test" for row in rows))

    def test_each_evidence_group_is_required_and_alternatives_are_accepted(self):
        prepared = {"spaceId": 10, "documents": {"slide": 21, "table": 22}}
        case = {
            "id": "test-alternatives", "category": "synthesis", "selected_documents": ["slide", "table"],
            "history": [], "question": "Compare the mechanisms.", "reference_answer": "Answer.",
            "expected": {"behavior": "answer", "evidence": [
                {"document": "slide", "pages": [4, 5]}, {"document": "table", "pages": [10]},
            ]},
        }
        api = MagicMock()
        for cited, passes in (
            ([(21, 5), (22, 10), (22, 11)], True),
            ([(21, 4), (21, 5)], False),
            ([(21, 5), (22, 10), (99, 3)], False),
        ):
            with self.subTest(cited=cited):
                api.call.return_value = 200, {
                    "answerFound": True, "answer": "Answer.",
                    "citations": [{"documentId": doc, "pageNumber": page} for doc, page in cited],
                }
                row = benchmark.ask_case(api, prepared, case, 1, strict_citations=False)
                self.assertIs(row["citationPass"], passes)
                self.assertEqual(api.call.call_args.kwargs["payload"]["documentIds"], [21, 22])

    def test_insufficient_evidence_is_graded_separately(self):
        row = {
            "httpStatus": 200, "answerFound": False, "answer": "The PDF gives no exact value.",
            "question": "What is the exact value?", "referenceAnswer": "Say that the value is absent.",
            "expected": {"behavior": "insufficient_evidence", "required_points": ["Explain the omission."]},
            "citationPass": None, "traceStatus": "matched", "latencyMs": 120,
        }
        unexpected = dict(row, answerFound=True, answer="42")
        grade = {"explainsLimit": True, "topicQuote": "exact value",
                 "matchesTopic": True, "suppliesFact": False}
        with patch.object(benchmark, "http", return_value=completion([grade])) as request:
            benchmark.judge_case(row, "test", "key")
            benchmark.judge_case(unexpected, "test", "key")
            request.assert_called_once()
        report = benchmark.report("test", [row, unexpected])
        self.assertEqual(report["quality"]["correctInsufficientEvidenceCases"], 1)
        self.assertEqual(report["quality"]["unexpectedAnswerCases"], 1)
        self.assertEqual(report["quality"]["answerCases"], 0)
        self.assertEqual(report["latencyMs"], {"samples": 2, "p50": 120, "p95": 120})
