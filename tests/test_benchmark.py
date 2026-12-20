import unittest
import hashlib
import json
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import MagicMock, patch

from test_judge import completion
from test_ragas import benchmark


class BenchmarkInputsTest(unittest.TestCase):
    def test_default_dev_dataset(self):
        corpus, dataset, prepared = benchmark.split_inputs("dev")
        files, rows = benchmark.load_inputs(corpus, dataset, "dev", all_in_split=True)
        self.assertEqual(set(files), {"doc_slide", "doc_table", "doc_tech"})
        self.assertEqual(Counter(row["split"] for row in rows), {"dev": 35})
        self.assertEqual(prepared.name, "prepared-dev.json")

    def test_default_test_uses_its_own_inputs(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(benchmark, "ROOT", Path(temp)):
            corpus, dataset, prepared = benchmark.split_inputs("test")
            corpus.parent.mkdir(parents=True)
            pdf = corpus.parent / "test.pdf"
            pdf.write_bytes(b"test fixture")
            document = {"path": pdf.name, "key": "test-doc", "pages": 1,
                        "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
            corpus.write_text(json.dumps({"documents": [document]}), encoding="utf-8")
            row = {"id": "test-case", "split": "test", "reference_answer": "A fact.",
                   "history": [], "selected_documents": ["test-doc"],
                   "expected": {"behavior": "answer", "required_points": ["A fact."],
                                "evidence": [{"document": "test-doc", "pages": [1]}]}}
            dataset.write_text(json.dumps(row), encoding="utf-8")
            self.assertEqual(prepared.name, "prepared-test.json")
            with patch("sys.argv", ["run_benchmark.py", "validate", "--split", "test"]):
                self.assertEqual(benchmark.main(), 0)
            dataset.write_text(json.dumps(dict(row, split="dev")), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Expected split test"):
                benchmark.load_inputs(corpus, dataset, "test", all_in_split=True)

            dev_corpus, _, _ = benchmark.split_inputs("dev")
            dev_corpus.parent.mkdir()
            duplicate = dict(document, path="renamed.pdf")
            dev_corpus.write_text(json.dumps({"documents": [duplicate]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "share a PDF"):
                benchmark.validate_corpus_separation(corpus, dev_corpus)

            prepared.parent.mkdir()
            prepared.write_text(json.dumps({
                "backend": "http://localhost:8080", "documents": {"test-doc": 1},
                "corpusHash": hashlib.sha256(dev_corpus.read_bytes()).hexdigest(),
            }), encoding="utf-8")
            api = MagicMock(base="http://localhost:8080")
            with self.assertRaisesRegex(ValueError, "does not match"):
                benchmark.load_prepared(api, {"test-doc": pdf}, corpus, prepared)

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
