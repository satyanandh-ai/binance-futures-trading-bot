#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Examples
--------
    python cli.py market --symbol BTCUSDT --side BUY --quantity 0.01
    python cli.py limit --symbol BTCUSDT --side SELL --quantity 0.01 --price 70000
    python cli.py stop-limit --symbol BTCUSDT --side SELL --quantity 0.01 \\
        --price 60000 --stop-price 61000
    python cli.py dashboard
    python cli.py positions
    python cli.py account
    python cli.py history --symbol BTCUSDT
    python cli.py export-logs
"""

import argparse
import os
import sys
from datetime import datetime

from dotenv import load_dotenv

from bot.client import BinanceAPIError, FuturesTestnetClient
from bot.display import (
    console,
    print_error,
    print_order_result,
    show_account,
    show_dashboard,
    show_history,
    show_positions,
)
from bot.logging_config import LOG_FILE, get_logger
from bot.orders import OrderManager

load_dotenv()
logger = get_logger()


def build_client() -> FuturesTestnetClient:
    api_key = os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET")
    return FuturesTestnetClient(api_key=api_key, api_secret=api_secret)


def cmd_order(args, order_type: str) -> int:
    try:
        client = build_client()
    except ValueError as exc:
        print_error(str(exc))
        return 1

    manager = OrderManager(client)
    result = manager.build_and_place(
        symbol=args.symbol,
        side=args.side,
        order_type=order_type,
        quantity=args.quantity,
        price=getattr(args, "price", None),
        stop_price=getattr(args, "stop_price", None),
    )
    print_order_result(result)
    return 0 if result.success else 1


def cmd_dashboard(args) -> int:
    try:
        client = build_client()
        account = client.get_account()
        positions = client.get_position_risk()
        open_orders = client.get_open_orders()
        show_dashboard(account, positions, open_orders)
        return 0
    except (ValueError, BinanceAPIError) as exc:
        print_error(str(exc))
        return 1


def cmd_positions(args) -> int:
    try:
        client = build_client()
        positions = client.get_position_risk(symbol=args.symbol)
        show_positions(positions)
        return 0
    except (ValueError, BinanceAPIError) as exc:
        print_error(str(exc))
        return 1


def cmd_account(args) -> int:
    try:
        client = build_client()
        account = client.get_account()
        show_account(account)
        return 0
    except (ValueError, BinanceAPIError) as exc:
        print_error(str(exc))
        return 1


def cmd_history(args) -> int:
    try:
        client = build_client()
        orders = client.get_all_orders(symbol=args.symbol, limit=args.limit)
        show_history(orders)
        return 0
    except (ValueError, BinanceAPIError) as exc:
        print_error(str(exc))
        return 1


def cmd_export_logs(args) -> int:
    if not os.path.exists(LOG_FILE):
        print_error("No log file found yet — place an order first.")
        return 1

    os.makedirs("logs", exist_ok=True)
    report_path = os.path.join("logs", "report.txt")
    with open(LOG_FILE, "r", encoding="utf-8") as src, open(report_path, "w", encoding="utf-8") as dst:
        dst.write(f"Trading Bot Log Export — generated {datetime.now().isoformat()}\n")
        dst.write("=" * 70 + "\n\n")
        dst.write(src.read())

    console.print(f"[bold green]Exported log report to {report_path}[/bold green]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Simplified trading bot for Binance Futures Testnet (USDT-M).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # market
    p_market = sub.add_parser("market", help="Place a MARKET order")
    p_market.add_argument("--symbol", required=True, help="e.g. BTCUSDT")
    p_market.add_argument("--side", required=True, help="BUY or SELL")
    p_market.add_argument("--quantity", required=True, help="Order quantity")
    p_market.set_defaults(func=lambda a: cmd_order(a, "MARKET"))

    # limit
    p_limit = sub.add_parser("limit", help="Place a LIMIT order")
    p_limit.add_argument("--symbol", required=True)
    p_limit.add_argument("--side", required=True)
    p_limit.add_argument("--quantity", required=True)
    p_limit.add_argument("--price", required=True)
    p_limit.set_defaults(func=lambda a: cmd_order(a, "LIMIT"))

    # stop-limit (bonus order type)
    p_stop = sub.add_parser("stop-limit", help="Place a STOP-LIMIT order (bonus)")
    p_stop.add_argument("--symbol", required=True)
    p_stop.add_argument("--side", required=True)
    p_stop.add_argument("--quantity", required=True)
    p_stop.add_argument("--price", required=True, help="Limit price once triggered")
    p_stop.add_argument("--stop-price", required=True, dest="stop_price", help="Trigger price")
    p_stop.set_defaults(func=lambda a: cmd_order(a, "STOP"))

    # dashboard
    p_dash = sub.add_parser("dashboard", help="Show account + positions + open orders")
    p_dash.set_defaults(func=cmd_dashboard)

    # positions
    p_pos = sub.add_parser("positions", help="Show open positions")
    p_pos.add_argument("--symbol", default=None)
    p_pos.set_defaults(func=cmd_positions)

    # account
    p_acc = sub.add_parser("account", help="Show account balance summary")
    p_acc.set_defaults(func=cmd_account)

    # history
    p_hist = sub.add_parser("history", help="Show recent order history for a symbol")
    p_hist.add_argument("--symbol", required=True)
    p_hist.add_argument("--limit", type=int, default=20)
    p_hist.set_defaults(func=cmd_history)

    # export-logs
    p_exp = sub.add_parser("export-logs", help="Export a clean log report to logs/report.txt")
    p_exp.set_defaults(func=cmd_export_logs)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:  # top-level safety net — nothing should crash the CLI raw
        logger.exception("UNHANDLED ERROR")
        print_error(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
