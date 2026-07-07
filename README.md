# Binance Futures Testnet Trading Bot

A small, clean Python CLI for placing and monitoring orders on **Binance Futures
Testnet (USDT-M)** — built with a proper API/CLI separation, structured logging,
and a live terminal dashboard rather than raw JSON dumps.

```
========================================
BINANCE FUTURES TESTNET DASHBOARD
========================================

Account Summary
  Total Wallet Balance      10000.00000000
  Available Balance          9875.32000000
  Total Unrealized PnL         12.45000000

Open Positions (1)
  Symbol     Side    Size    Entry Price   Mark Price   Unrealized PnL
  BTCUSDT    LONG    0.01    67250.10      67370.55     +1.2045

Open Orders (1)
  Symbol     Side   Type    Qty     Price     Status
  BTCUSDT    BUY    LIMIT   0.01    65000.00  NEW
```

## Features

- **Place orders**: MARKET, LIMIT, and a bonus **STOP-LIMIT** order type
- **Both sides**: BUY and SELL
- **CLI validation**: symbol, side, order type, quantity, and price are all
  checked before anything is sent to Binance
- **Rich terminal output**: order requests/responses, account summary, open
  positions, order history, and a combined dashboard — rendered as tables,
  not raw JSON
- **Structured logging**: every request, response, and error is written to
  `logs/trading_bot.log` (API signatures are redacted from the log)
- **Clean architecture**: API client, order logic, validation, and display
  are four separate modules — each independently unit-testable
- **Unit tests**: 24 tests covering validators and order logic (API client
  is mocked, no network calls needed to test business logic)

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py           # Signed REST client for Binance Futures Testnet
    orders.py            # Order placement logic (validation -> API -> result)
    validators.py        # Input validation rules
    logging_config.py    # Rotating file logger
    display.py           # Rich-based terminal rendering (tables, dashboard)
  tests/
    test_validators.py
    test_orders.py
  cli.py                  # CLI entry point (argparse)
  requirements.txt
  .env.example
  logs/                   # trading_bot.log written here at runtime
```

## Setup

### 1. Get Binance Futures Testnet credentials

1. Go to https://testnet.binancefuture.com and register/log in (GitHub login supported).
2. Once logged in, generate an **API Key** and **API Secret** from the testnet dashboard.
3. The testnet gives you a virtual balance (usually 10,000 USDT) to trade with — no real funds are involved.

### 2. Install dependencies

```bash
git clone <this-repo-url>
cd trading_bot
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_api_secret_here
```

## Usage

### Place a MARKET order

```bash
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.01
```

### Place a LIMIT order

```bash
python cli.py limit --symbol BTCUSDT --side SELL --quantity 0.01 --price 70000
```

### Place a STOP-LIMIT order (bonus feature)

```bash
python cli.py stop-limit --symbol BTCUSDT --side SELL --quantity 0.01 \
  --price 60000 --stop-price 61000
```

### View the dashboard (account + positions + open orders)

```bash
python cli.py dashboard
```

### Other commands

```bash
python cli.py account                        # wallet/margin/PnL summary
python cli.py positions                       # open positions with live PnL
python cli.py history --symbol BTCUSDT        # recent order history
python cli.py export-logs                     # writes logs/report.txt
```

Run `python cli.py <command> --help` for the full option list of any command.

## Sample Output

**Successful MARKET order:**

```
╭─ Order Request ─────────────────╮
│  symbol      BTCUSDT             │
│  side        BUY                 │
│  type        MARKET              │
│  quantity    0.01                │
╰──────────────────────────────────╯
╭─ Order Response ─────────────────╮
│  orderId       123456789         │
│  status        FILLED            │
│  executedQty   0.01               │
│  avgPrice      67250.10          │
╰──────────────────────────────────╯
╭──────────────────────────────────╮
│ ✔ SUCCESS — order accepted        │
╰──────────────────────────────────╯
```

**Invalid input caught before any API call:**

```
╭─ Order Request ─────────────────╮
│  symbol      BTCUSDT             │
│  side        BUY                 │
│  type        LIMIT               │
│  quantity    0.01                │
╰──────────────────────────────────╯
╭──────────────────────────────────╮
│ ✘ FAILED — Price is required for  │
│   LIMIT orders.                   │
╰──────────────────────────────────╯
```

## Logging

Every request/response/error is logged to `logs/trading_bot.log` in a
consistent format:

```
2026-07-07 16:34:07 | INFO  | trading_bot | REQUEST POST /fapi/v1/order params={...signature redacted...}
2026-07-07 16:34:07 | INFO  | trading_bot | RESPONSE POST /fapi/v1/order status=200 body={...}
2026-07-07 16:34:07 | INFO  | trading_bot | ORDER PLACED symbol=BTCUSDT side=BUY type=MARKET orderId=123456789
```

Validation failures and API/network errors are logged at `WARNING`/`ERROR`
level respectively, so `grep ERROR logs/trading_bot.log` gives a quick audit
trail of everything that went wrong. `python cli.py export-logs` bundles the
current log into a shareable `logs/report.txt`.

## Testing

```bash
pytest tests/ -v
```

24 tests cover input validation (valid/invalid symbols, sides, quantities,
prices) and order-manager logic (successful orders, validation short-circuit
before any API call, and API-error handling) using a mocked API client — no
network access or real credentials required to run the test suite.

## Design Notes / Assumptions

- Implemented with raw `requests` + HMAC-SHA256 signing rather than the
  `python-binance` SDK, so the signing/auth flow is fully visible and easy
  to extend (e.g. adding new signed endpoints is a few lines in `client.py`).
- `STOP` order type was chosen as the bonus order type since it's natively
  supported by Binance Futures and maps cleanly onto the existing
  validation/order pipeline (`stop-limit` in the CLI).
- Quantities and prices are validated as positive numbers only; exchange-
  specific constraints (tick size, lot size, minimum notional) are enforced
  server-side by Binance and surfaced to the user via the standard error
  path rather than duplicated client-side.
- `recvWindow` defaults to 5000ms; adjust in `bot/client.py` if you're on a
  slow connection and see timestamp errors.
- All console output is rendered through `rich`; the raw API log stays
  separate in `logs/trading_bot.log` so the terminal experience stays clean
  while the audit trail stays complete.

## License

MIT — built as part of an application task.
