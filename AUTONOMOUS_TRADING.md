# Amrielle autonomous trading foundation

## Current status

The repository now has an exchange-neutral **paper-trading** engine. It accepts
strategy proposals, validates them, applies deterministic risk controls,
simulates fills, persists simulated balances and positions, and appends an
audit trail.

It does **not** connect to Robinhood, Coinbase, or another exchange, and it
does not place real orders. Setting AMRIELLE_LIVE_TRADING_ENABLED=true raises
an error because no live adapter exists. Never place broker credentials in
source files, state files, the journal, or workflow logs.

## Paper-mode defaults

- Simulated starting capital: $100
- Maximum position value: 10% of simulated capital
- Daily realized-loss stop: 2% of simulated capital
- Maximum orders per UTC day: 5
- No short selling
- State file: trading_state.json
- Append-only audit log: trading_audit.jsonl

Run tests with: python -m unittest discover -s tests -p 'test_trading_engine.py' -v

The values above are simulation settings only, not a real-money allocation or
permission to trade.

## Required before live trading

1. Select and verify the brokerage/exchange and exact API product.
2. Implement its adapter behind a narrow broker interface, using official APIs,
   least-privilege scopes, and a separate secret store.
3. Confirm API terms permit the intended automated activity. A ChatGPT connector
   does not automatically grant the independent GitHub worker account access.
4. Add idempotency keys, order reconciliation, stale-price rejection,
   partial-fill handling, rate-limit handling, and slippage checks.
5. Add independent total-exposure, per-asset, daily-drawdown, order-frequency,
   and emergency-stop controls.
6. Run sustained paper-trading tests and preserve all decisions and outcomes.
7. Have the account owner configure and explicitly authorize a fixed capital
   allocation and risk limits before enabling any live adapter.

Autonomous decisions within an owner-authorized mandate are the target.
Unrestricted custody, withdrawals, leverage, or unlimited loss are not.
