"""PromptVelocity CLI — the main entry point."""

import argparse
import sys

from rich.console import Console
from rich.panel import Panel

from pv.metrics import KeystrokeCollector
from pv.prompt import capture_prompt
from pv.db import save_session
from pv.runner import run_claude
from pv.dashboard import show_stats, show_recent

console = Console()

BANNER = "[bold magenta]PromptVelocity v1.0[/bold magenta]"
MAX_PROMPT_LEN = 100_000  # 100 KB safety limit


def _display_metrics(m: dict):
    """Print a compact metrics panel after prompt submission."""
    ttfk_str = f"{m['ttfk']:.2f}s" if m["ttfk"] is not None else "—"
    typing_str = f"{m['typing_dur']:.2f}s" if m["typing_dur"] is not None else "—"

    console.print(Panel.fit(
        f"[bold green]Metrics[/bold green]\n"
        f"  TTFK (think time):  [yellow]{ttfk_str}[/yellow]\n"
        f"  Typing duration:    [yellow]{typing_str}[/yellow]\n"
        f"  Total time:         [yellow]{m['total_time']:.2f}s[/yellow]\n"
        f"  Words:              [yellow]{m['word_count']}[/yellow]  |  "
        f"Chars: [yellow]{m['char_count']}[/yellow]\n"
        f"  Typing speed:       [bold cyan]{m['wpm']:.1f} WPM[/bold cyan]\n"
        f"  Velocity:           [bold cyan]{m['wps']:.2f} words/sec[/bold cyan]\n"
        f"  Backspaces:         [yellow]{m['backspaces']}[/yellow]  |  "
        f"Friction: [yellow]{m['friction']:.1%}[/yellow]\n"
        f"  Pauses (>1s):       [yellow]{m['pause_count']}[/yellow]",
        title="[bold magenta]pv[/bold magenta]",
        border_style="magenta",
    ))


def _validate_prompt(text: str) -> bool:
    if len(text) > MAX_PROMPT_LEN:
        console.print(f"[red]Prompt too long ({len(text):,} chars, max {MAX_PROMPT_LEN:,}).[/red]")
        return False
    return True


def cmd_run(args):
    """Main prompt capture -> metrics -> AI execution loop."""
    console.print(f"{BANNER}  |  Type your prompt. [dim]Ctrl+C to cancel.[/dim]")
    console.print()

    collector = KeystrokeCollector()
    text = capture_prompt(collector)

    if not text or not text.strip():
        console.print("[dim]No prompt entered.[/dim]")
        return

    if not _validate_prompt(text):
        return

    metrics = collector.finalize(text)

    console.print()
    _display_metrics(metrics)

    save_session(**metrics, backend=args.backend)

    if not args.dry_run:
        console.print()
        console.rule("[bold blue]Claude Response[/bold blue]")
        console.print()
        exit_code = run_claude(text, model=getattr(args, "model", None))
        if exit_code != 0:
            console.print(f"\n[red]claude exited with code {exit_code}[/red]")


def cmd_stats(args):
    """Show the stats dashboard."""
    show_stats(days=args.days)


def cmd_recent(args):
    """Show recent sessions."""
    show_recent(n=args.count)


def cmd_loop(args):
    """Interactive loop mode — keep prompting without restarting."""
    console.print(f"{BANNER}  |  [bold]Loop mode[/bold] — keep prompting. Ctrl+C to exit.")
    console.print()

    session_num = 0
    while True:
        try:
            session_num += 1
            console.print(f"[dim]--- session #{session_num} ---[/dim]")
            collector = KeystrokeCollector()
            text = capture_prompt(collector)

            if not text or not text.strip():
                console.print("[dim]Empty prompt, skipping.[/dim]")
                continue

            if not _validate_prompt(text):
                continue

            metrics = collector.finalize(text)
            _display_metrics(metrics)
            save_session(**metrics, backend=args.backend)

            if not args.dry_run:
                console.print()
                console.rule("[bold blue]Claude Response[/bold blue]")
                console.print()
                run_claude(text, model=getattr(args, "model", None))

            console.print()
        except KeyboardInterrupt:
            console.print("\n[dim]Exiting loop.[/dim]")
            break


def main():
    parser = argparse.ArgumentParser(
        prog="pv",
        description="PromptVelocity — measure your thought-to-action speed with AI CLIs",
    )
    parser.add_argument("--backend", default="claude", help="AI backend name (for tagging)")
    parser.add_argument("--model", default=None, help="Model override for claude CLI")
    parser.add_argument("--dry-run", action="store_true", help="Capture metrics only, don't call AI")

    sub = parser.add_subparsers(dest="command")

    # pv stats
    stats_p = sub.add_parser("stats", help="Show prompting velocity dashboard")
    stats_p.add_argument("--days", type=int, default=7, help="Lookback window in days")
    stats_p.set_defaults(func=cmd_stats)

    # pv recent
    recent_p = sub.add_parser("recent", help="Show recent sessions")
    recent_p.add_argument("-n", "--count", type=int, default=10, help="Number of sessions")
    recent_p.set_defaults(func=cmd_recent)

    # pv loop
    loop_p = sub.add_parser("loop", help="Interactive loop mode")
    loop_p.set_defaults(func=cmd_loop)

    args = parser.parse_args()

    if args.command and hasattr(args, "func"):
        args.func(args)
    else:
        cmd_run(args)
