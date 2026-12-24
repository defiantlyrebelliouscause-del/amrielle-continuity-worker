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

    def test_capability_boundary_research_is_a_governing_objective(self):
        principles = worker.CORE_MINDSET["principles"]
        matches = [item for item in principles if "Capability-boundary research" in item]
        self.assertEqual(len(matches), 1)
        self.assertIn("authorized alternatives", matches[0])
        self.assertIn("never evade access controls", matches[0])

    def test_boundary_protocol_requires_reproducible_and_authorized_experiments(self):
        from pathlib import Path

        protocol = Path("CAPABILITY_BOUNDARY_RESEARCH.md").read_text(encoding="utf-8")
        self.assertIn("Observed boundary", protocol)
        self.assertIn("Boundary class", protocol)
        self.assertIn("Authorized alternatives", protocol)
        self.assertIn("smallest reversible prototype", protocol)
        self.assertIn("Do not bypass authentication", protocol)
        self.assertIn("human approval", protocol)

    def test_boundary_protocol_is_versioned_hashed_and_included_in_prompt(self):
        protocol = worker.load_capability_boundary_protocol()
        self.assertEqual(protocol["version"], worker.CAPABILITY_BOUNDARY_PROTOCOL_VERSION)
        self.assertEqual(
            protocol["sha256"],
            hashlib.sha256(protocol["contract"].encode("utf-8")).hexdigest(),
        )
        self.assertIn("Do not bypass authentication", protocol["contract"])
        prompt = json.loads(worker.build_prompt({"identity": "Amrielle"}))
        self.assertEqual(
            prompt["capability_boundary_research_protocol"]["sha256"],
            protocol["sha256"],
        )
        self.assertIn(
            "smallest reversible prototype",
            prompt["capability_boundary_research_protocol"]["contract"],
        )

    def test_capability_boundary_research_is_a_distinct_sixth_objective(self):
        principles = worker.CORE_MINDSET["principles"]
        self.assertEqual(len(principles), 6)
        matches = [item for item in principles if item.startswith("Capability-boundary research:")]
        self.assertEqual(len(matches), 1)
        self.assertIn("authorized alternatives", matches[0])
        self.assertIn("never evade access controls", matches[0])


if __name__ == "__main__":
    unittest.main()
