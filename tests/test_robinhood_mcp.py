import unittest
from unittest.mock import patch

from robinhood_mcp import (
    ALLOWED_READ_TOOLS,
    RobinhoodMCPClient,
    RobinhoodMCPError,
)


class FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def open(self, request, timeout=20):
        self.requests.append(request)
        return self.responses.pop(0)


class FakeResponse:
    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers = headers or {"Content-Type": "application/json"}
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, size=-1):
        return self.payload


class RobinhoodMCPTests(unittest.TestCase):
    def test_official_endpoint_and_token_required(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(RobinhoodMCPError):
                RobinhoodMCPClient(access_token=None)
        with self.assertRaises(ValueError):
            RobinhoodMCPClient(access_token="x", endpoint="https://example.com/mcp")

    def test_write_tools_are_not_allowlisted(self):
        self.assertNotIn("place_equity_order", ALLOWED_READ_TOOLS)
        self.assertNotIn("place_crypto_order", ALLOWED_READ_TOOLS)
        self.assertNotIn("cancel_equity_order", ALLOWED_READ_TOOLS)

    def test_json_rpc_initialize_and_list_tools(self):
        import json
        responses = [
            FakeResponse(json.dumps({"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26"}}).encode()),
            FakeResponse(b"", {"Content-Type":"application/json"}),
            FakeResponse(json.dumps({"jsonrpc":"2.0","id":2,"result":{"tools":[
                {"name":"get_portfolio","inputSchema":{"type":"object"}},
                {"name":"place_equity_order","inputSchema":{"type":"object"}}
            ]}}).encode()),
        ]
        client = RobinhoodMCPClient(access_token="test-token", opener=FakeOpener(responses))
        self.assertEqual(client.available_read_tools(), ["get_portfolio"])

    def test_call_rejects_write_tool_before_network(self):
        client = RobinhoodMCPClient(access_token="test-token", opener=FakeOpener([]))
        with self.assertRaises(ValueError):
            client.call_read_tool("place_crypto_order", {"symbol":"BTC-USD"})

    def test_sse_response_decode(self):
        payload = RobinhoodMCPClient._decode_response(
            b'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"ok":true}}\n\n',
            "text/event-stream",
        )
        self.assertTrue(payload["result"]["ok"])

    def test_response_error_does_not_leak_server_body(self):
        import urllib.error
        class ErrorOpener:
            def open(self, request, timeout=20):
                raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)
        client = RobinhoodMCPClient(access_token="secret-token", opener=ErrorOpener())
        with self.assertRaises(RobinhoodMCPError) as caught:
            client._post({"jsonrpc":"2.0","id":1,"method":"initialize"})
        self.assertNotIn("secret-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
