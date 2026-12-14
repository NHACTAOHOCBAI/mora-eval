import sys, asyncio, tempfile, json, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_ragas as verify


class ReplayTest(unittest.TestCase):
    def test_comparison_does_not_reward_missing_scores(self):
        report = {"case/original/faithfulness": dict(mean=0.25, errors=0),
                  "case/variant/faithfulness": dict(mean=0.75, errors=0)}
        key = "case/variant/faithfulness"
        self.assertEqual(verify.compare(report)[key]["delta"], 0.5)
        report[key]["errors"] = 1
        self.assertIsNone(verify.compare(report)[key]["delta"])

    @unittest.skipUnless((verify.ROOT / "0010/samples.jsonl").exists(), "requires saved dev run")
    def test_frozen_pairs(self):
        directory = verify.ROOT / "0010"
        frozen = verify.snapshots(directory)
        pairs = verify.diagnostic_inputs(directory)
        self.assertEqual(len(pairs), 8)
        for key, data in pairs.items():
            case, label = key.split("/")
            original = frozen[case + "/original"]
            before = original["retrieved_contexts"]
            after = data["retrieved_contexts"]
            self.assertEqual(dict(data, retrieved_contexts=before), original)
            if label == "original":
                self.assertEqual(before, after)
            elif label == "withoutLossSource":
                self.assertEqual(after, before[:2] + before[3:])
            elif label == "withQuestion":
                self.assertEqual(after[1:], before)
                self.assertIn(data["user_input"], after[0])
            else:
                self.assertEqual([s.split("\n", 1)[1] for s in after], before)
                self.assertTrue(any("Cột bảng" in s for s in after))

    def test_positions_keep_order_and_skip_missing_text(self):
        capture = {"sources": [{"text": "a"}, {"text": " "},
                               {"text": "b", "diagramPosition": "right", "diagramEvidence": True}]}
        self.assertEqual(verify.ragas_contexts(capture, include_positions=False), ["a", "b"])
        revised = verify.ragas_contexts(capture)
        self.assertEqual(revised[0], "a")
        self.assertTrue(revised[1].endswith("right]\nb"))
        self.assertEqual(capture["sources"][2]["text"], "b")

    def test_real_metrics_with_fake_llm(self):
        try:
            from ragas.metrics.collections import Faithfulness, ContextRecall
        except ImportError:
            self.skipTest("Install requirements-ragas.txt")
        async def generate(prompt, schema):
            if schema.__name__ == "StatementGeneratorOutput":
                return schema(statements=["fact"])
            if schema.__name__ == "NLIStatementOutput":
                return schema(statements=[dict(statement="fact", reason="yes", verdict=1)])
            return schema(classifications=[dict(statement="fact", reason="yes", attributed=1)])
        from ragas.llms import llm_factory
        from openai import AsyncOpenAI
        llm = llm_factory("gpt-4o-mini", client=AsyncOpenAI(api_key="mock"))
        llm.agenerate = generate
        recorder = verify.Recorder(llm)
        metrics = {"faithfulness": (Faithfulness(llm=llm), "response"),
                   "contextRecall": (ContextRecall(llm=llm), "reference")}
        data = dict(user_input="question", response="fact", reference="fact", retrieved_contexts=["fact"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            self.assertEqual(asyncio.run(verify.replay({"case": data}, path, metrics, recorder, 2)), 0)
            rows = list(map(json.loads, (path / "scores.jsonl").read_text().splitlines()))
            self.assertEqual([len(row["details"]) for row in rows], [2, 1, 2, 1])
            self.assertEqual([row["score"] for row in rows], [1]*4)
