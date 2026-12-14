import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_relevance as verify


class DiagnosticsTest(unittest.IsolatedAsyncioTestCase):
    def test_warning_pairs(self):
        warning = "\n\nMình chỉ tổng hợp được phần có căn cứ trong phạm vi đã đọc."
        row = dict(caseId="dev-material-compare", question="q", outcome="partial_coverage",
                   answer="unchanged" + warning)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "samples.jsonl").write_text(json.dumps(row), encoding="utf8")
            data = verify.prepare_coverage(path)
        self.assertEqual(len(data["cases"]), 6)
        results = {}
        for label, case in data["cases"].items():
            original = label.startswith("original")
            self.assertEqual(case["response"], row["answer"] if original else "unchanged")
            for metric in ("default", "vi"):
                results[f"{label}/{metric}"] = {"score": 0 if original else .5}
        results["original-2/default"] = {"error": "TimeoutError"}
        summary = verify.summarize(data, results)
        self.assertIsNone(summary["comparison"]["default"]["delta"])
        self.assertEqual(summary["comparison"]["vi"]["delta"], .5)

    def test_missing_pair(self):
        result = verify.summarize({"cases": {"x": {"saved": .5}}},
            {"x/default": {"score": .8}, "x/vi": {"error": "TimeoutError"}})
        self.assertEqual(result["paired"], 0)
        self.assertIsNone(result["means"]["delta"])
        self.assertEqual(result["errors"], 1)

    async def test_diagnostics(self):
        try:
            from openai import AsyncOpenAI
            from ragas.llms import llm_factory
            from ragas.embeddings.base import embedding_factory
        except ImportError:
            self.skipTest("Requires Ragas")
        async with AsyncOpenAI(api_key="offline") as client:
            llm = llm_factory("gpt-4o-mini", client=client)
            emb = embedding_factory("openai", model=verify.EMBEDDING, client=client)

            async def generate(prompt, schema):
                if schema.__name__ == "NLIStatementOutput":
                    return schema(statements=[dict(statement="ack0", reason="source", verdict=1)])
                vi = "Write the generated question in Vietnamese." in prompt
                return schema(question="vi" if vi else "en", noncommittal=int(not vi))

            async def one(text):
                return [1., 0.]

            async def many(texts):
                return [[.6, .8] for _ in texts]

            llm.agenerate = generate
            emb.aembed_text = one
            emb.aembed_texts = many
            data = dict(cases={"x": dict(saved=.1, question="q", response="a")},
                        contexts={"right": ["ack0"]}, statements={"original": "ack0"})
            with tempfile.TemporaryDirectory() as tmp, patch("ragas.llms.llm_factory", return_value=llm), patch("ragas.embeddings.base.embedding_factory", return_value=emb):
                summary = await verify.measure(data, Path(tmp), client, "gpt-4o-mini", 1)
                rows = list(map(json.loads, (Path(tmp) / "scores.jsonl").read_text().splitlines()))
                self.assertEqual(summary["errors"], 0, rows)
                self.assertEqual(summary["ack"]["ack/right/original"], [1])
                self.assertAlmostEqual(summary["means"]["delta"], .6)
                self.assertTrue(rows[1]["allNoncommittal"])
                self.assertEqual(rows[2]["unique"], 1)
                self.assertEqual(len(rows[2]["questions"]), 3)
                self.assertAlmostEqual(rows[2]["questions"][0]["cosine"], .6)
