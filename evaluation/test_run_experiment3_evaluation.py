"""Offline tests for E3 prompt validation and streamed result metadata."""
from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation import run_experiment3_evaluation as e3


class PromptValidationTests(unittest.TestCase):
    def test_loads_prompt_ids_and_reference_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompts.jsonl"
            path.write_text(json.dumps({"prompt_id": "Q1", "prompt": "Help", "reference_answer": "Ref"}) + "\n")
            self.assertEqual(e3.load_prompts(path), [{"prompt_id": "Q1", "prompt": "Help", "reference_answer": "Ref"}])

    def test_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompts.jsonl"
            row = {"prompt_id": "Q1", "prompt": "Help"}
            path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValueError, "unique"):
                e3.load_prompts(path)

    def test_rejects_missing_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompts.jsonl"
            path.write_text(json.dumps({"prompt_id": "Q1"}) + "\n")
            with self.assertRaisesRegex(ValueError, "prompt must be"):
                e3.load_prompts(path)


class OfflineGenerationPathTests(unittest.TestCase):
    def test_records_stream_token_count_finish_reason_and_seeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "model"
            model.mkdir()
            dataset = root / "prompts.jsonl"
            output = root / "result.jsonl"
            dataset.write_text(json.dumps({"prompt_id": "Q1", "prompt": "Prompt", "reference_answer": "Ref"}) + "\n")
            mlx_pkg = types.ModuleType("mlx")
            mlx_pkg.__path__ = []
            mx = types.ModuleType("mlx.core")
            mlx_pkg.core = mx
            mx.random = types.SimpleNamespace(seed=lambda seed: None)
            mlx = types.ModuleType("mlx_lm")
            mlx.load = lambda *args, **kwargs: ("model", "tokenizer")
            mlx.stream_generate = lambda *args, **kwargs: iter([
                types.SimpleNamespace(text="Answer", generation_tokens=4, finish_reason=None),
                types.SimpleNamespace(text=" done", generation_tokens=5, finish_reason="stop"),
            ])
            sample_utils = types.ModuleType("mlx_lm.sample_utils")
            sample_utils.make_sampler = lambda **kwargs: "sampler"
            with patch.dict(sys.modules, {"mlx": mlx_pkg, "mlx.core": mx, "mlx_lm": mlx, "mlx_lm.sample_utils": sample_utils}), patch.object(
                sys, "argv", ["run_experiment3_evaluation.py", "--model", str(model), "--dataset", str(dataset),
                              "--output", str(output), "--model-name", "test", "--seed", "7", "--training-seed", "43"]
            ):
                self.assertEqual(e3.main(), 0)
            result = json.loads(output.read_text().strip())
            self.assertEqual(result["generated_response"], "Answer done")
            self.assertEqual(result["generation"]["generated_token_count"], 5)
            self.assertEqual(result["generation"]["finish_reason"], "stop")
            self.assertEqual(result["generation"]["seed"], 7)
            self.assertEqual(result["model"]["training_seed"], 43)
            self.assertTrue(result["output_timestamp_utc"].endswith("+00:00"))
            self.assertEqual(len(result["test_set_sha256"]), 64)
            self.assertEqual(result["test_set_version"], "sha256:" + result["test_set_sha256"])
            with self.assertRaises(SystemExit):
                with patch.dict(sys.modules, {"mlx": mlx_pkg, "mlx.core": mx, "mlx_lm": mlx, "mlx_lm.sample_utils": sample_utils}), patch.object(
                    sys, "argv", ["run_experiment3_evaluation.py", "--model", str(model), "--dataset", str(dataset),
                                  "--output", str(output), "--model-name", "test", "--seed", "7"]
                ):
                    e3.main()


if __name__ == "__main__":
    unittest.main()
