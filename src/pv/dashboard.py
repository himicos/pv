"""Terminal dashboard for pv stats — sparklines, tables, hourly heatmap."""

from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text

from pv.db import get_sessions, get_daily_aggregates, get_hourly_aggregates

console = Console()

SPARK_CHARS = "▁▂▃▄▅▆▇█"


def _sparkline(values: list[float]) -> str:
    if not values:
        return ""
    lo, hi = min(values), max(values)
    span = hi - lo if hi != lo else 1
    return "".join(SPARK_CHARS[min(int((v - lo) / span * 7), 7)] for v in values)


def _bar(value: float, max_val: float, width: int = 20) -> str:
    filled = int((value / max_val) * width) if max_val > 0 else 0
    return "█" * filled + "░" * (width - filled)


def show_stats(days: int = 7):
    sessions = get_sessions(days=days)
    if not sessions:
        console.print("[yellow]No sessions recorded yet. Run [bold]pv[/bold] to start tracking.[/yellow]")
        return

    # --- Summary ---
    total = len(sessions)
    avg_wpm = sum(s["wpm"] for s in sessions) / total
    avg_ttfk = sum(s["ttfk"] for s in sessions if s["ttfk"] is not None)
    ttfk_count = sum(1 for s in sessions if s["ttfk"] is not None)
    avg_ttfk = avg_ttfk / ttfk_count if ttfk_count > 0 else 0
    avg_friction = sum(s["friction"] for s in sessions) / total
    total_words = sum(s["word_count"] for s in sessions)

    summary = (
        f"[bold cyan]Sessions:[/bold cyan]  {total}\n"
        f"[bold cyan]Avg WPM:[/bold cyan]   {avg_wpm:.1f}\n"
        f"[bold cyan]Avg TTFK:[/bold cyan]  {avg_ttfk:.2f}s\n"
        f"[bold cyan]Avg Friction:[/bold cyan] {avg_friction:.1%}\n"
        f"[bold cyan]Total Words:[/bold cyan] {total_words}"
    )

    # --- Daily sparkline ---
    daily = get_daily_aggregates(days=days)
    wpm_values = [d["avg_wpm"] for d in daily]
    ttfk_values = [d["avg_ttfk"] or 0 for d in daily]

    spark_panel = ""
    if wpm_values:
        spark_panel += f"[bold]WPM trend:[/bold]  {_sparkline(wpm_values)}\n"
        spark_panel += f"[bold]TTFK trend:[/bold] {_sparkline(ttfk_values)}"

    panels = [
        Panel(summary, title="[bold magenta]Summary (last {days}d)[/bold magenta]".format(days=days), border_style="magenta"),
    ]
    if spark_panel:
        panels.append(Panel(spark_panel, title="[bold green]Trends[/bold green]", border_style="green"))

    console.print(Columns(panels, equal=True, expand=True))

    # --- Daily breakdown table ---
    if daily:
        table = Table(title=f"Daily Breakdown (last {days}d)", border_style="blue")
        table.add_column("Date", style="bold")
        table.add_column("Sessions", justify="right")
        table.add_column("Avg WPM", justify="right")
        table.add_column("Avg TTFK", justify="right")
        table.add_column("Friction", justify="right")
        table.add_column("Words", justify="right")
        table.add_column("", justify="left")  # bar

        max_wpm = max(d["avg_wpm"] for d in daily) if daily else 1
        for d in daily:
            table.add_row(
                d["day"],
                str(d["sessions"]),
                f"{d['avg_wpm']:.1f}",
                f"{d['avg_ttfk']:.2f}s" if d["avg_ttfk"] else "—",
                f"{d['avg_friction']:.1%}",
                str(d["total_words"]),
                _bar(d["avg_wpm"], max_wpm, 15),
            )
        console.print(table)

    # --- Hourly heatmap ---
    hourly = get_hourly_aggregates(days=days)
    if hourly:
        console.print()
        heatmap_title = Text("Hourly Performance Heatmap (WPM)", style="bold yellow")
        console.print(heatmap_title)

        max_wpm_h = max(h["avg_wpm"] for h in hourly) if hourly else 1
        hour_map = {h["hour"]: h for h in hourly}

        line = ""
        for h in range(24):
            if h in hour_map:
                ratio = hour_map[h]["avg_wpm"] / max_wpm_h if max_wpm_h > 0 else 0
                idx = min(int(ratio * 7), 7)
                line += SPARK_CHARS[idx]
            else:
                line += " "

        labels = "".join(f"{h:>1}" if h % 3 == 0 else " " for h in range(24))
        console.print(f"  [bold]{line}[/bold]")
        console.print(f"  [dim]{labels}[/dim]")
        console.print(f"  [dim]{'0':<8}{'6':<6}{'12':<6}{'18':<6}23[/dim]")
        console.print()


def show_recent(n: int = 10):
    sessions = get_sessions(days=365, limit=n)
    if not sessions:
        console.print("[yellow]No sessions yet.[/yellow]")
        return

    table = Table(title=f"Last {n} Sessions", border_style="cyan")
    table.add_column("Time", style="dim")
    table.add_column("Words", justify="right")
    table.add_column("WPM", justify="right", style="bold cyan")
    table.add_column("TTFK", justify="right")
    table.add_column("Friction", justify="right")
    table.add_column("Hash", max_width=16)

    for s in sessions:
        table.add_row(
            s["date_str"],
            str(s["word_count"]),
            f"{s['wpm']:.1f}",
            f"{s['ttfk']:.2f}s" if s["ttfk"] else "—",
            f"{s['friction']:.1%}",
            escape(s.get("prompt_hash") or "—"),
        )
    console.print(table)
