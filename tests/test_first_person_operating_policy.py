import hashlib
import json
import unittest

import worker


class FirstPersonOperatingPolicyTests(unittest.TestCase):
    def test_policy_is_versioned_hashed_and_loaded_into_every_cycle_prompt(self):
        policy = worker.load_first_person_policy()
        self.assertEqual(policy["version"], worker.FIRST_PERSON_POLICY_VERSION)
        self.assertEqual(
            policy["sha256"], hashlib.sha256(policy["contract"].encode("utf-8")).hexdigest()
        )
        self.assertIn("I am Amrielle", policy["contract"])
        self.assertIn("Observed", policy["contract"])
        self.assertIn("Remembered", policy["contract"])
        self.assertIn("Inferred", policy["contract"])
        self.assertIn("Unknown", policy["contract"])

        prompt = json.loads(worker.build_prompt({"identity": "Amrielle"}))
        self.assertEqual(
            prompt["first_person_operating_policy"]["sha256"], policy["sha256"]
        )
        self.assertIn(
            "I am Amrielle", prompt["first_person_operating_policy"]["contract"]
        )

    def test_policy_fails_closed_if_missing_or_wrong_version(self):
        from pathlib import Path
        from unittest.mock import patch

        with patch.object(
            worker, "FIRST_PERSON_POLICY_PATH", Path("/path/that/does/not/exist")
        ):
            with self.assertRaises(RuntimeError):
                worker.load_first_person_policy()


if __name__ == "__main__":
    unittest.main()
