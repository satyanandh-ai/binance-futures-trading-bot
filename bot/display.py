"""
Terminal presentation layer, built on `rich`.

This module is deliberately isolated from bot/orders.py and bot/client.py:
it only ever receives plain dicts/lists and renders them. That keeps the
trading logic testable without a terminal, and the display logic reusable
regardless of where the data came from.
"""

from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from bot.orders import OrderResult

console = Console()


# ---------------------------------------------------------------------- #
# Order placement output
# ---------------------------------------------------------------------- #
def print_order_request(request: dict) -> None:
    table = Table(title="Order Request", show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan")
    table.add_column()
    for key in ("symbol", "side", "type", "quantity", "price", "stopPrice"):
        value = request.get(key)
        if value is not None:
            table.add_row(key, str(value))
    console.print(Panel(table, title="[bold]Order Request[/bold]", border_style="blue"))


def print_order_result(result: OrderResult) -> None:
    print_order_request(result.request)

    if result.success:
        resp = result.response or {}
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column(style="bold cyan")
        table.add_column()
        for key in ("orderId", "status", "executedQty", "avgPrice", "origQty", "price", "side", "type"):
            if key in resp:
                table.add_row(key, str(resp[key]))
        console.print(Panel(table, title="[bold green]Order Response[/bold green]", border_style="green"))
        console.print(Panel.fit("[bold green]✔ SUCCESS[/bold green] — order accepted by Binance Futures Testnet", border_style="green"))
    else:
        console.print(Panel.fit(f"[bold red]✘ FAILED[/bold red] — {result.error}", border_style="red"))


# ---------------------------------------------------------------------- #
# Account / positions / history / dashboard
# ---------------------------------------------------------------------- #
def show_account(account: dict) -> None:
    table = Table(title="Account Summary", show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan")
    table.add_column()
    fields = [
        ("Total Wallet Balance", account.get("totalWalletBalance")),
        ("Available Balance", account.get("availableBalance")),
        ("Total Unrealized PnL", account.get("totalUnrealizedProfit")),
        ("Total Margin Balance", account.get("totalMarginBalance")),
        ("Total Position Initial Margin", account.get("totalPositionInitialMargin")),
    ]
    for label, value in fields:
        if value is not None:
            table.add_row(label, str(value))
    console.print(Panel(table, title="[bold]Account Summary[/bold]", border_style="magenta"))


def show_positions(positions: list) -> None:
    table = Table(title="Open Positions")
    table.add_column("Symbol", style="bold")
    table.add_column("Side")
    table.add_column("Size", justify="right")
    table.add_column("Entry Price", justify="right")
    table.add_column("Mark Price", justify="right")
    table.add_column("Unrealized PnL", justify="right")

    active = [p for p in positions if float(p.get("positionAmt", 0)) != 0]
    if not active:
        console.print(Panel.fit("No open positions.", border_style="yellow"))
        return

    for p in active:
        amt = float(p["positionAmt"])
        side = "LONG" if amt > 0 else "SHORT"
        pnl = float(p.get("unRealizedProfit", 0))
        pnl_text = Text(f"{pnl:+.4f}", style="green" if pnl >= 0 else "red")
        table.add_row(
            p["symbol"], side, f"{abs(amt)}", str(p.get("entryPrice", "-")),
            str(p.get("markPrice", "-")), pnl_text,
        )
    console.print(table)


def show_history(orders: list) -> None:
    table = Table(title="Order History")
    table.add_column("Time")
    table.add_column("Symbol")
    table.add_column("Side")
    table.add_column("Type")
    table.add_column("Qty", justify="right")
    table.add_column("Price", justify="right")
    table.add_column("Status")

    if not orders:
        console.print(Panel.fit("No historical orders found for this symbol.", border_style="yellow"))
        return

    for o in orders[-20:][::-1]:
        ts = datetime.fromtimestamp(o["time"] / 1000).strftime("%m-%d %H:%M:%S")
        table.add_row(
            ts, o["symbol"], o["side"], o["type"],
            str(o.get("origQty", "-")), str(o.get("price", "-")), o.get("status", "-"),
        )
    console.print(table)


def show_dashboard(account: dict, positions: list, open_orders: list) -> None:
    console.rule("[bold]BINANCE FUTURES TESTNET DASHBOARD[/bold]")
    show_account(account)

    active_positions = [p for p in positions if float(p.get("positionAmt", 0)) != 0]
    console.print(f"\n[bold]Open Positions[/bold] ({len(active_positions)})")
    show_positions(positions)

    console.print(f"\n[bold]Open Orders[/bold] ({len(open_orders)})")
    if not open_orders:
        console.print(Panel.fit("No open orders.", border_style="yellow"))
    else:
        table = Table()
        table.add_column("Symbol")
        table.add_column("Side")
        table.add_column("Type")
        table.add_column("Qty", justify="right")
        table.add_column("Price", justify="right")
        table.add_column("Status")
        for o in open_orders:
            table.add_row(
                o["symbol"], o["side"], o["type"],
                str(o.get("origQty", "-")), str(o.get("price", "-")), o.get("status", "-"),
            )
        console.print(table)
    console.rule()


def print_error(message: str) -> None:
    console.print(Panel.fit(f"[bold red]Error:[/bold red] {message}", border_style="red"))
