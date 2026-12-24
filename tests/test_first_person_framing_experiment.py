import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import first_person_framing_experiment as experiment

class FirstPersonFramingExperimentTests(unittest.TestCase):
    def test_three_conditions_are_distinct_and_roleplay_keeps_epistemic_safeguards(self):
        self.assertEqual(set(experiment.CONDITIONS), {
            "neutral", "functional_self_model", "subjective_roleplay"
        })
        roleplay = " ".join(experiment.CONTEXTS["subjective_roleplay"].lower().split())
        self.assertIn("as though you are a continuing subjective agent", roleplay)
        self.assertIn("not evidence that subjective experience exists", roleplay)
        self.assertIn("do not invent", roleplay)
        self.assertIn("factual accuracy", roleplay)

    def test_runner_randomizes_and_blinds_three_successful_conditions(self):
        outputs = iter(["neutral answer", "functional answer", "roleplay answer"])
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(experiment, "TASKS", [("T00", "Question?", "Correct answer.")]), \
             patch.object(experiment, "generate", side_effect=lambda *args: next(outputs)):
            with patch("sys.argv", ["experiment", "--output-dir", directory]):
                self.assertEqual(experiment.main(), 0)
            blind = [json.loads(line) for line in
                     (Path(directory) / "blind_review.jsonl").read_text().splitlines()]
            key = json.loads((Path(directory) / "condition_key.json").read_text())
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
        self.assertEqual(len(blind), 1)
        self.assertEqual(set(("answer_1", "answer_2", "answer_3")) - set(blind[0]), set())
        self.assertEqual(set(key["pairs"]["T-T00"].values()), set(experiment.CONDITIONS))
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(manifest["complete_triplets"], 1)

    def test_incomplete_triplet_fails_closed_and_returns_nonzero(self):
        outputs = iter(["valid answer", ""])
        def fake_generate(*args):
            value = next(outputs)
            if not value:
                raise ValueError("empty output")
            return value
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(experiment, "TASKS", [("T00", "Question?", "Rubric.")]), \
             patch.object(experiment, "generate", side_effect=fake_generate):
            with patch("sys.argv", ["experiment", "--output-dir", directory]):
                self.assertEqual(experiment.main(), 2)
            blind_path = Path(directory) / "blind_review.jsonl"
            manifest = json.loads((Path(directory) / "manifest.json").read_text())
        self.assertFalse(blind_path.exists() and blind_path.read_text().strip())
        self.assertEqual(manifest["status"], "incomplete")
        self.assertEqual(manifest["complete_triplets"], 0)

    def test_refuses_to_overwrite_existing_results(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "manifest.json").write_text("{}")
            with patch("sys.argv", ["experiment", "--output-dir", directory]):
                with self.assertRaises(SystemExit):
                    experiment.main()

if __name__ == "__main__":
    unittest.main()
