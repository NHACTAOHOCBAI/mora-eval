import importlib.util
import io
import json
import os
import sys
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

spec = importlib.util.spec_from_file_location('benchmark', Path(__file__).resolve().parents[1] / 'run_benchmark.py')
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


class RagasTest(unittest.TestCase):
    def test_results_and_failures(self):
        calls = []
        class Judge:
            def __init__(self, **kwargs): pass
            def record(self, **kwargs):
                calls.append(kwargs)
                if kwargs.get('response') == 'error':
                    raise RuntimeError('secret')
                return types.SimpleNamespace(value=0.75)

        class Faithfulness(Judge):
            async def ascore(self, *, user_input, response, retrieved_contexts):
                return self.record(response=response, retrieved_contexts=retrieved_contexts)

        class AnswerRelevancy(Judge):
            def __init__(self, *, llm, embeddings):
                self.embeddings = embeddings
                self.prompt = types.SimpleNamespace(instruction='baseline')
                self.strictness = 3

            async def ascore(self, *, user_input, response):
                if response == "vi_error" and "Vietnamese" in self.prompt.instruction:
                    raise RuntimeError("secret")
                return self.record(response=response)

        class ContextMetric(Judge):
            async def ascore(self, *, user_input, reference, retrieved_contexts):
                return self.record(reference=reference, retrieved_contexts=retrieved_contexts)

        class Metrics(types.ModuleType):
            ContextPrecisionWithReference = ContextRecall = ContextMetric

        metrics = Metrics('ragas.metrics.collections')
        metrics.Faithfulness = Faithfulness
        metrics.AnswerRelevancy = AnswerRelevancy
        modules = {
            'openai': types.SimpleNamespace(AsyncOpenAI=MagicMock()),
            'ragas': types.ModuleType('ragas'),
            'ragas.llms': types.SimpleNamespace(llm_factory=lambda *a, **kw: types.SimpleNamespace(agenerate=None)),
            'ragas.metrics': types.ModuleType('ragas.metrics'),
            'ragas.metrics.collections': metrics,
            'ragas.embeddings': types.ModuleType('ragas.embeddings'),
            'ragas.embeddings.base': types.SimpleNamespace(embedding_factory=lambda *a, **kw: types.SimpleNamespace(aembed_text=None, aembed_texts=None)),
        }
        with tempfile.TemporaryDirectory() as temp, patch.dict('sys.modules', modules), patch.dict(os.environ, {'OPENAI_API_KEY': 'test'}), patch('importlib.metadata.version', return_value='0.4.4'):
            directory = Path(temp)
            rows = []
            for name in ('ok', 'no_reference', 'wrong_space', 'empty', 'refusal', 'error', 'missing', 'negative'):
                capture = directory / (name + '.json')
                if name != 'missing':
                    capture.write_text(json.dumps({'requestId': name, 'spaceId': 2 if name == 'wrong_space' else 1, 'sources': [] if name == 'empty' else [{'text': 'context'}]}))
                rows.append({'caseId': name, 'requestId': name, 'spaceId': 1, 'question': 'question', 'referenceAnswer': 'reference', 'answerFound': name != 'refusal', 'answer': 'error' if name == 'error' else 'answer', 'captureFile': str(capture)})
                if name == 'negative':
                    rows[-1]['expected'] = {'behavior': 'insufficient_evidence'}
                if name == 'missing':
                    rows[-1]['answer'] = 'vi_error'
                if name == 'ok':
                    rows[-1]['captureFile'] = capture.relative_to(directory).as_posix()
                if name in ('no_reference', 'error'):
                    rows[-1].pop('referenceAnswer')
            samples = directory / 'samples.jsonl'
            original = ''.join(json.dumps(row) + '\n' for row in rows)
            samples.write_text(original)
            with patch('sys.stderr', new_callable=io.StringIO) as log:
                result = benchmark.ragas_grade(types.SimpleNamespace(directory=directory, judge_model='test'))
            progress = log.getvalue()
            self.assertIn('[1/8] ok faithfulness running', progress)
            self.assertIn('score=0.750', progress)
            self.assertIn('error (RuntimeError)', progress)
            self.assertNotIn('secret', progress)
            self.assertIn('[8/8] negative contextRecall skipped', progress)
            self.assertIn('scored=4 skipped=1 errors=3', progress)
            output = [json.loads(line) for line in (directory / 'ragas_samples.jsonl').read_text().splitlines()]
            self.assertEqual(result, 1)
            self.assertEqual([r['status'] for r in output], ['scored', 'scored', 'error', 'scored', 'scored', 'error', 'error', 'skipped'])
            self.assertEqual(output[1]['metrics']['contextRecall']['status'], 'skipped')
            self.assertEqual(output[2]['reason'], 'capture_mismatch')
            self.assertEqual(calls[0]['retrieved_contexts'], ['context'])
            report = json.loads((directory / 'ragas_report.json').read_text())
            self.assertEqual(report['metrics']['faithfulness']['mean'], 0.75)
            self.assertEqual(report['metrics']['contextRecall']['scored'], 2)
            self.assertEqual(report['metrics']['contextRecall']['coverage'], 2/7)
            self.assertEqual(report['scored'], 4)
            self.assertEqual(output[3]['metrics']['faithfulness']['reason'], 'empty_context')
            self.assertEqual(output[4]['metrics']['answerRelevancy']['reason'], 'no_answer')
            self.assertEqual(output[4]['metrics']['answerRelevancyVi']['reason'], 'no_answer')
            self.assertEqual(output[7]['metrics']['answerRelevancyVi']['status'], 'skipped')
            self.assertEqual(report['metrics']['answerRelevancyVi']['scored'], 4)
            self.assertEqual(report['metrics']['answerRelevancyVi']['errors'], 2)
            self.assertEqual(output[6]['metrics']['answerRelevancyVi']['reason'], 'RuntimeError')
            self.assertEqual(output[6]['metrics']['answerRelevancy']['score'], 0.75)
            self.assertEqual(report['relevancyConfig']['answerRelevancy']['instruction'], 'baseline')
            self.assertIn('Vietnamese', report['relevancyConfig']['answerRelevancyVi']['instruction'])
            self.assertEqual(output[4]['metrics']['contextPrecision']['status'], 'scored')
            self.assertEqual(output[7]['reason'], 'insufficient_evidence_case')
            for metric in report['metrics'].values():
                self.assertEqual(sum(metric[k] for k in ('scored', 'skipped', 'errors')), len(rows))
            self.assertEqual(samples.read_text(), original)

if __name__ == '__main__': unittest.main()
