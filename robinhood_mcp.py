"""Read-only Robinhood Trading MCP client for Amrielle.

Uses Robinhood's official Streamable HTTP MCP endpoint. Authentication is
provided by an external OAuth 2.1 client through an environment variable;
this module never performs interactive login, stores tokens, or logs secrets.
Only explicitly allowlisted read tools can be called. No order-writing tools
are exposed in this stage.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


DEFAULT_ENDPOINT = "https://agent.robinhood.com/mcp/trading"
ALLOWED_READ_TOOLS = frozenset({
    "get_portfolio",
    "get_realized_pnl",
    "get_pnl_trade_history",
    "get_watchlists",
    "get_watchlist_items",
    "get_equity_historicals",
    "get_equity_fundamentals",
    "get_financials",
    "get_equity_price_book",
    "get_equity_technical_indicators",
    "get_equity_positions",
    "get_equity_tax_lots",
    "get_equity_quotes",
    "get_equity_orders",
    "get_equity_tradability",
    "get_currency_pairs",
    "get_crypto_quotes",
    "get_crypto_positions",
    "get_crypto_orders",
    "get_crypto_tax_lots",
    "get_crypto_account_onboarding_info",
})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not forward an OAuth bearer token through an HTTP redirect."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RobinhoodMCPError(RuntimeError):
    """Sanitized connection, protocol, or tool error."""


@dataclass
class MCPResponse:
    payload: dict[str, Any]
    session_id: str | None = None


class RobinhoodMCPClient:
    def __init__(self, access_token=None, endpoint=None, timeout=20, opener=None):
        self.endpoint = endpoint or os.getenv("ROBINHOOD_MCP_ENDPOINT", DEFAULT_ENDPOINT)
        if not self.endpoint.startswith("https://agent.robinhood.com/"):
            raise ValueError("Robinhood MCP endpoint must use Robinhood's official HTTPS host")
        self.access_token = access_token or os.getenv("ROBINHOOD_MCP_ACCESS_TOKEN")
        if not self.access_token:
            raise RobinhoodMCPError(
                "Missing OAuth access token. Complete Robinhood's official external-agent "
                "authorization and provide a short-lived token through a secure runtime secret."
            )
        self.timeout = max(3, min(int(timeout), 60))
        self.opener = opener or urllib.request.build_opener(_NoRedirect())
        self.session_id = None
        self._request_id = 0
        self._initialized = False
        self._tools_cache = None

    def _next_id(self):
        self._request_id += 1
        return self._request_id

    @staticmethod
    def _decode_response(raw, content_type):
        text = raw.decode("utf-8")
        if "text/event-stream" not in (content_type or "").lower():
            return json.loads(text) if text.strip() else {}
        messages = []
        data_lines = []
        for line in text.splitlines() + [""]:
            if line.startswith("data:"):
                data_lines.append(line[5:].strip())
            elif not line and data_lines:
                data = "\n".join(data_lines)
                if data and data != "[DONE]":
                    messages.append(json.loads(data))
                data_lines = []
        if not messages:
            raise RobinhoodMCPError("Robinhood MCP returned no JSON-RPC message")
        return messages[-1]

    def _post(self, message, notification=False):
        headers = {
            "Authorization": "Bearer " + self.access_token,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(message).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                session = response.headers.get("Mcp-Session-Id") or self.session_id
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise RobinhoodMCPError("Robinhood MCP response exceeded the 2 MB safety limit")
                if notification:
                    self.session_id = session
                    return MCPResponse({}, session)
                payload = self._decode_response(raw, response.headers.get("Content-Type", ""))
                self.session_id = session
        except urllib.error.HTTPError as exc:
            # Never include response bodies or headers: they may contain sensitive details.
            if exc.code in (401, 403):
                reason = "authorization required or expired; reconnect through Robinhood"
            elif exc.code == 429:
                reason = "Robinhood rate limit reached"
            else:
                reason = f"Robinhood MCP HTTP error {exc.code}"
            raise RobinhoodMCPError(reason) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise RobinhoodMCPError("Could not reach Robinhood MCP endpoint") from None
        if isinstance(payload, dict) and payload.get("error"):
            error = payload["error"]
            code = error.get("code") if isinstance(error, dict) else "unknown"
            raise RobinhoodMCPError(f"Robinhood MCP JSON-RPC error ({code})")
        return MCPResponse(payload, self.session_id)

    def _rpc(self, method, params=None):
        message = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": method,
        }
        if params is not None:
            message["params"] = params
        return self._post(message).payload.get("result", {})

    def initialize(self):
        if self._initialized:
            return
        self._rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "amrielle-continuity-worker", "version": "0.1.0"},
        })
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, notification=True)
        self._initialized = True

    def list_tools(self, refresh=False):
        self.initialize()
        if self._tools_cache is not None and not refresh:
            return self._tools_cache
        tools = []
        cursor = None
        for _ in range(10):
            params = {"cursor": cursor} if cursor else {}
            result = self._rpc("tools/list", params)
            tools.extend(result.get("tools", []))
            cursor = result.get("nextCursor")
            if not cursor:
                break
        else:
            raise RobinhoodMCPError("Robinhood MCP tool listing exceeded pagination safety limit")
        self._tools_cache = tools
        return tools

    def available_read_tools(self):
        return sorted(
            tool.get("name") for tool in self.list_tools()
            if isinstance(tool, dict) and tool.get("name") in ALLOWED_READ_TOOLS
        )

    def call_read_tool(self, name, arguments=None):
        if name not in ALLOWED_READ_TOOLS:
            raise ValueError("Tool is not on Amrielle's read-only Robinhood allowlist")
        tools = {tool.get("name"): tool for tool in self.list_tools()}
        if name not in tools:
            raise RobinhoodMCPError(f"Expected read-only tool is not available: {name}")
        if not isinstance(arguments or {}, dict):
            raise ValueError("Tool arguments must be an object")
        # The MCP server remains authoritative for its live schema and validation.
        result = self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
        if result.get("isError"):
            raise RobinhoodMCPError(f"Robinhood read tool failed: {name}")
        return result

    def read_market_and_positions(self, equity_symbols=None, crypto_symbols=None):
        """Collect only the read-only account/market context requested by caller."""
        output = {
            "provider": "Robinhood",
            "mode": "read_only",
            "equity_quotes": None,
            "crypto_quotes": None,
            "equity_positions": None,
            "crypto_positions": None,
            "portfolio": None,
        }
        calls = [
            ("get_portfolio", {}, "portfolio"),
            ("get_equity_positions", {}, "equity_positions"),
            ("get_crypto_positions", {}, "crypto_positions"),
        ]
        if equity_symbols:
            calls.append(("get_equity_quotes", {"symbols": list(equity_symbols)[:20]}, "equity_quotes"))
        if crypto_symbols:
            calls.append(("get_crypto_quotes", {"symbols": list(crypto_symbols)[:20]}, "crypto_quotes"))
        for name, arguments, key in calls:
            if name in self.available_read_tools():
                output[key] = self.call_read_tool(name, arguments)
        return output


def main():
    """Safe diagnostic: report only tool names, never account data or tokens."""
    client = RobinhoodMCPClient()
    print(json.dumps({
        "provider": "Robinhood",
        "mode": "read_only",
        "available_read_tools": client.available_read_tools(),
        "live_order_tools_enabled": False,
    }, indent=2))


if __name__ == "__main__":
    main()
