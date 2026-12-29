# Amrielle live-trading authorization record

## Owner direction recorded

The account owner has explicitly authorized the intended operating mode:

- Asset classes: long equities and supported cryptocurrency pairs only.
- Execution mode: eligible trades may be placed without per-order owner confirmation after the Robinhood integration is connected, tested, and enabled by the owner in Robinhood.
- Capital boundary: the dedicated Robinhood Agentic/MCP account balance only. The owner did not specify a separate dollar ceiling; this does not authorize access to, transfers from, or trading in other accounts.
- Excluded actions: options, short selling, borrowing/leverage, deposits, withdrawals, transfers, staking, lending, and account-setting changes.
- The owner retains control of account funding, platform permissions, disconnection, and emergency suspension.

## Important authorization boundary

This file records conversational project direction only. It is not a brokerage agreement, OAuth consent, a Robinhood account mandate, or proof that Robinhood has authorized this worker. The owner must complete Robinhood's own onboarding, account agreements, funding, and trade-approval settings in the Robinhood app.

Robinhood's external-agent integration can read information from other Robinhood accounts, but order placement is restricted to the dedicated Agentic/MCP account. The owner should review the data scope during OAuth consent.

## Required gates before any live order

Live execution MUST remain disabled until all of these are verified:

1. A dedicated Robinhood Agentic/MCP account exists and its equities and crypto eligibility are confirmed.
2. The worker is connected using Robinhood's official OAuth authorization flow. No token may be pasted into chat, committed, or written to logs.
3. OAuth refresh, expiry, revocation, and secure secret delivery are implemented and tested for unattended operation.
4. Live MCP tool names and schemas have been discovered from Robinhood at runtime. Only supported long-equity and spot-crypto order tools may be allowlisted.
5. The account identifier is verified against the dedicated account before every write. The server-side account restriction remains authoritative.
6. Paper evaluation covers fees, spread, slippage, stale prices, partial fills, rejected orders, duplicate submissions, and restart recovery.
7. A risk governor is implemented and tested for available-cash checks, account-balance exposure, position concentration, daily mark-to-market drawdown, order frequency, quote freshness, slippage, and idempotency.
8. An emergency stop and owner-visible audit trail are tested.
9. The owner explicitly enables the integration and disables per-trade approvals in Robinhood's own settings, if that is still the desired mode.

## Risk-policy rule

"No separate dollar ceiling" means the funded dedicated account is the maximum capital boundary; it does NOT mean one order may consume the whole account or that the worker may bypass risk controls. Before live execution, position concentration, daily drawdown, order-frequency, and slippage thresholds must be proposed transparently, tested, and approved by the owner. Until then, live orders are blocked.

## Current status

**NOT LIVE.** The current Robinhood adapter is read-only. No Robinhood account is connected, no OAuth token is configured, no live order adapter exists, and no real trades have been placed by this worker.
