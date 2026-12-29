# Amrielle autonomous trading and Robinhood integration

## Current implementation status

The existing paper engine is a simulated execution layer. This branch adds a
Robinhood Trading MCP **read-only client** for equities and cryptocurrency.
It uses Robinhood's official Streamable HTTP MCP endpoint:
https://agent.robinhood.com/mcp/trading

The adapter discovers the tools Robinhood actually exposes at runtime. It
allows only a fixed set of read operations (portfolio, positions, quotes,
historicals, supported crypto pairs and order history). It explicitly blocks
order placement and cancellation. It does not create or store credentials,
perform OAuth login, or send trades.

## Robinhood account and authorization

Robinhood's external-agent product requires the account owner to connect an
external agent through Robinhood's OAuth flow and open a dedicated MCP account.
The dedicated account is the only account in which an external agent may place
orders, while the integration can have read access to other Robinhood financial
accounts. Review the scope carefully before authorizing.

Official onboarding:
https://robinhood.com/us/en/support/articles/onboarding-an-external-agent/

Official trading capabilities and safety controls:
https://robinhood.com/us/en/support/articles/trading-with-your-agent/

Robinhood says the MCP supports account/portfolio, market-data, equities, and
crypto tools. Crypto trading requires a corresponding crypto account and
acceptance of the updated crypto agreement/disclosures, and availability is
jurisdiction-dependent.

## Runtime authentication

The client expects a short-lived OAuth access token supplied by a secure
runtime secret named ROBINHOOD_MCP_ACCESS_TOKEN. Optionally set
ROBINHOOD_MCP_ENDPOINT; it must remain on Robinhood's official HTTPS host.

Do not paste tokens into chat, commit them, place them in state.json, journal
files, workflow logs, or source code. Do not use unofficial Robinhood APIs or
mobile-app credentials. The current adapter does not implement OAuth refresh
or a durable secret broker. Therefore it is not yet suitable for unattended
six-hour scheduled sessions until a supported secure OAuth refresh mechanism
is configured and tested.

Safe local diagnostic (prints tool names only):
python robinhood_mcp.py

This requires an already authorized OAuth access token in the process
environment. It does not display balances, positions, account numbers, or
credentials.

## Autonomous operation roadmap

1. Complete Robinhood's official external-agent OAuth onboarding and create
   the dedicated MCP account. Review which accounts the read scope includes.
2. Configure a secure, short-lived runtime token source; implement refresh
   and revocation handling before unattended worker use.
3. Run read-only sync and verify equity/crypto data schemas and account scope.
4. Complete sustained paper trading using fresh quotes and realistic fees,
   spreads, slippage, and partial-fill assumptions.
5. Implement a separately reviewed order adapter using only Robinhood's
   official MCP tools, server-side account restrictions, and idempotency IDs.
6. Enforce owner-authorized capital, per-position and total-exposure caps,
   daily mark-to-market drawdown, order frequency, stale-quote checks,
   max slippage, duplicate-order prevention, and an emergency stop.
7. Enable live execution only after explicit account-owner authorization,
   completed tests, and a verified kill switch.

Never enable live trading by setting a flag alone. Robinhood's agentic account
holds real assets; an authorized external agent may trade without per-trade
approval if the account owner disables trade approvals. The owner remains
responsible for monitoring and losses. Withdrawals, transfers, funding, and
leverage changes remain outside this worker's authority.
