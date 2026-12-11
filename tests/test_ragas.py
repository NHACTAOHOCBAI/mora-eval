import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('benchmark', Path(__file__).resolve().parents[1] / 'run_benchmark.py')
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


class RagasTest(unittest.TestCase):
    def test_results_and_failures(self):
        calls = []
        class Judge:
            def __init__(self, **kwargs): pass
            def score(self, **kwargs):
                calls.append(kwargs)
                if kwargs['response'] == 'error': raise RuntimeError('secret')
                return types.SimpleNamespace(value=0.75)
        class Metrics(types.ModuleType):
            Faithfulness = AnswerRelevancy = LLMContextPrecisionWithReference = LLMContextRecall = Judge
        modules = {
            'openai': types.SimpleNamespace(OpenAI=lambda **kw: None),
            'ragas': types.ModuleType('ragas'),
            'ragas.llms': types.SimpleNamespace(llm_factory=lambda *a, **kw: None),
            'ragas.metrics': types.ModuleType('ragas.metrics'),
            'ragas.metrics.collections': Metrics('ragas.metrics.collections'),
        }
        with tempfile.TemporaryDirectory() as temp, patch.dict('sys.modules', modules), patch.dict(os.environ, {'OPENAI_API_KEY': 'test'}), patch('importlib.metadata.version', return_value='0.4.4'):
            directory = Path(temp)
            rows = []
            for name in ('ok', 'wrong_space', 'empty', 'refusal', 'error', 'missing'):
                capture = directory / (name + '.json')
                if name != 'missing':
                    capture.write_text(json.dumps({'requestId': name, 'spaceId': 2 if name == 'wrong_space' else 1, 'sources': [] if name == 'empty' else [{'text': 'context'}]}))
                rows.append({'caseId': name, 'requestId': name, 'spaceId': 1, 'question': 'question', 'referenceAnswer': 'reference', 'answerFound': name != 'refusal', 'answer': 'error' if name == 'error' else 'answer', 'captureFile': str(capture)})
            samples = directory / 'samples.jsonl'
            original = ''.join(json.dumps(row) + '\n' for row in rows)
            samples.write_text(original)
            result = benchmark.ragas_grade(types.SimpleNamespace(directory=directory, judge_model='test'))
            output = [json.loads(line) for line in (directory / 'ragas_samples.jsonl').read_text().splitlines()]
            self.assertEqual(result, 1)
            self.assertEqual([r['status'] for r in output], ['scored', 'error', 'skipped', 'skipped', 'error', 'error'])
            self.assertEqual(output[1]['reason'], 'capture_mismatch')
            self.assertEqual(calls[0]['retrieved_contexts'], ['context'])
            self.assertEqual(json.loads((directory / 'ragas_report.json').read_text())['metrics']['faithfulness']['mean'], 0.75)
            self.assertEqual(samples.read_text(), original)

if __name__ == '__main__': unittest.main()
