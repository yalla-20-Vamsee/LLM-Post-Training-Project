"""Lightweight standard-library tests for the reusable evaluation pipeline."""

import json
import tempfile
import unittest
from pathlib import Path

from evaluation.run_evaluation import (
    DatasetValidationError,
    build_result,
    load_dataset,
    run_evaluation,
    write_results,
)


class DatasetValidationTests(unittest.TestCase):
    def test_loads_valid_records_and_ignores_blank_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "valid.jsonl"
            path.write_text('{"prompt":"help", "completion":"answer"}\n\n', encoding="utf-8")
            self.assertEqual(load_dataset(path), [{"prompt": "help", "completion": "answer"}])

    def test_rejects_malformed_json_with_line_number(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text('{not json}\n', encoding="utf-8")
            with self.assertRaisesRegex(DatasetValidationError, "line 1: invalid JSON"):
                load_dataset(path)

    def test_rejects_missing_prompt_and_non_string_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text(json.dumps({"completion": 3}) + "\n", encoding="utf-8")
            with self.assertRaises(DatasetValidationError) as caught:
                load_dataset(path)
            self.assertIn("'prompt' must be a non-empty string", str(caught.exception))
            self.assertIn("'completion' must be a string", str(caught.exception))

    def test_rejects_empty_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.jsonl"
            path.write_text("\n", encoding="utf-8")
            with self.assertRaisesRegex(DatasetValidationError, "contains no records"):
                load_dataset(path)


class OutputAndEvaluationTests(unittest.TestCase):
    def test_write_results_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "out.jsonl"
            path.write_text("keep me\n", encoding="utf-8")
            with self.assertRaisesRegex(FileExistsError, "Refusing to overwrite"):
                write_results(path, [])
            self.assertEqual(path.read_text(encoding="utf-8"), "keep me\n")

    def test_result_has_standard_metadata_and_missing_response_status(self):
        result = build_result(
            index=1, example={"prompt": "q", "completion": "ref"}, response=" ",
            model_name="test-model", model_path=Path("model"), adapter_path=Path("adapter"),
            temperature=0.0, max_tokens=200,
        )
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["generation"], {"temperature": 0.0, "max_tokens": 200})
        self.assertEqual(result["model"]["adapter_path"], "adapter")
        self.assertEqual(result["status"], "missing_response")

    def test_evaluation_passes_lora_and_generation_settings_and_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model_path, adapter_path = root / "model", root / "adapter"
            model_path.mkdir()
            adapter_path.mkdir()
            output = root / "nested" / "result.jsonl"
            calls = {}

            def fake_load(model, **kwargs):
                calls["load"] = (model, kwargs)
                return "model-object", "tokenizer-object"

            def fake_generate(model, tokenizer, prompt, **kwargs):
                calls["generate"] = (prompt, kwargs)
                return "generated"

            result = run_evaluation(
                examples=[{"prompt": "prompt", "completion": "reference"}],
                model_path=model_path, adapter_path=adapter_path, output_path=output,
                temperature=0.0, max_tokens=200, model_name="model-name",
                load_model=fake_load, generate_response=fake_generate,
                make_sampler=lambda **kwargs: kwargs,
            )
            self.assertEqual(calls["load"][1], {"adapter_path": str(adapter_path)})
            self.assertEqual(calls["generate"][1]["max_tokens"], 200)
            self.assertEqual(calls["generate"][1]["sampler"], {"temp": 0.0})
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved, result[0])
            self.assertEqual(saved["generated_response"], "generated")


if __name__ == "__main__":
    unittest.main()
