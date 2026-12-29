import unittest

from integration_manager import (
    integration_registry, select_integration, record_integration_decision,
)


class IntegrationManagerTests(unittest.TestCase):
    def test_catalog_is_app_agnostic_and_includes_multiple_protocols(self):
        registry = integration_registry({})
        protocols = {item["protocol"] for item in registry["adapters"]}
        self.assertTrue({"github_rest", "https_json", "oauth2", "https_webhook", "mcp"} <= protocols)

    def test_selection_is_investigation_only_and_prefers_read_only(self):
        registry = integration_registry({})
        choice = select_integration(registry, "read public service data")
        self.assertIsNotNone(choice)
        self.assertEqual(choice["decision"], "investigate_only")
        self.assertFalse(choice["execution_permitted"])
        self.assertEqual(choice["adapter_id"], "generic_rest_readonly")

    def test_persisted_status_is_sanitized_and_secrets_are_not_exposed(self):
        state = {"integration_registry": {"mcp_client": {
            "lifecycle_status": "awaiting_authorization",
            "api_key": "never-show",
            "notes": "review pending",
        }}}
        record = next(x for x in integration_registry(state)["adapters"] if x["id"] == "mcp_client")
        self.assertEqual(record["lifecycle_status"], "awaiting_authorization")
        self.assertNotIn("api_key", record)

    def test_decisions_require_known_adapter_and_status(self):
        state = {}
        record_integration_decision(state, "mcp_client", "selected", "candidate chosen")
        self.assertEqual(state["integration_registry"]["mcp_client"]["lifecycle_status"], "selected")
        with self.assertRaises(ValueError):
            record_integration_decision(state, "unknown", "connected")
        with self.assertRaises(ValueError):
            record_integration_decision(state, "mcp_client", "authorized")

    def test_raw_credentials_are_removed_on_write(self):
        state = {"integration_registry": {"mcp_client": {"api_key": "secret", "notes": "old"}}}
        record_integration_decision(state, "mcp_client", "awaiting_authorization", "consent required")
        self.assertNotIn("api_key", state["integration_registry"]["mcp_client"])


if __name__ == "__main__":
    unittest.main()
