# Binance Futures Testnet Trading Bot (Python)

This project is a simplified trading bot for **Binance Futures Testnet (USDT-M)**.
It supports:
- `BUY` and `SELL`
- `MARKET` and `LIMIT` orders
- CLI input validation
- Structured logging of API requests/responses/errors
- Clean code separation (client/API layer + CLI layer)

## Project Structure

```text
.
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance API wrapper + signing + HTTP handling
│   ├── logging_config.py  # file + console logger setup
│   ├── orders.py          # order placement and output summary prep
│   └── validators.py      # input validation and normalization
├── logs/
│   └── .gitkeep
├── .env.example
├── cli.py                 # CLI entry point
├── README.md
└── requirements.txt
```

## Setup

1. Create and activate a Python 3 virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create your env file:

```bash
cp .env.example .env
```

4. Add Binance Futures Testnet credentials in `.env`:

```env
BINANCE_API_KEY=...
BINANCE_API_SECRET=...
```

5. Ensure your Binance Futures Testnet account is active and funded with test USDT.

## Binance Testnet Base URL

All requests use:

```text
https://testnet.binancefuture.com
```

## How to Run

### MARKET order example

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-file logs/market_order.log
```

### LIMIT order example

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000 --log-file logs/limit_order.log
```

### CLI parameters

- `--symbol` (required): Example `BTCUSDT`
- `--side` (required): `BUY` or `SELL`
- `--type` (required): `MARKET` or `LIMIT`
- `--quantity` (required): Positive numeric quantity
- `--price` (required for LIMIT): Positive numeric price
- `--base-url` (optional): Defaults to Binance Futures Testnet URL
- `--api-key` / `--api-secret` (optional): Override env credentials
- `--log-file` (optional): Defaults to `logs/trading_bot.log`

## Output

The CLI prints:
- order request summary
- order response details (`orderId`, `status`, `executedQty`, `avgPrice` if available)
- success/failure message

## Logging

Logs include:
- outgoing API request metadata
- API responses
- validation errors
- network/API exceptions

Use separate log files per run if you want cleaner deliverables, e.g.:
- `logs/market_order.log`
- `logs/limit_order.log`

## Assumptions

- Credentials are for **Binance Futures Testnet**, not mainnet.
- Symbol exists on USDT-M Futures (e.g., `BTCUSDT`).
- Quantity/price respect Binance symbol filters (lot size, tick size, min notional).
- For `LIMIT`, order uses `timeInForce=GTC`.

