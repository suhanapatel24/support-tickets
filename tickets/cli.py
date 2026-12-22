"""Usage: python -m tickets.cli data/tickets.json"""
import argparse
import sys

from .loader import TicketFileError, load_tickets
from .summary import summarize


def format_summary(summary: dict) -> str:
    lines = [f"Total tickets: {summary['total']}"]
    for group in ("status", "category", "priority"):
        lines.append(f"\nBy {group}:")
        lines += [f"  {name}: {count}" for name, count in sorted(summary[group].items())]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize support tickets.")
    parser.add_argument("path", help="JSON file of tickets")
    args = parser.parse_args(argv)
    try:
        tickets = load_tickets(args.path)
    except TicketFileError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(format_summary(summarize(tickets)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
